//! Bridge preselection to native plugin pick fields. SolidCraft 0.53's picker
//! excludes the active sketch for EXTERNAL_POINTS, which `sketch_point` maps to.
use crate::{Error, call};
use serde_json::{Value, json};

/// Native pickers send local references while editing a sketch, and external
/// references outside the editor. Resolve only local references against the
/// active sketch; retain explicit external owners for cross-sketch validation.
pub fn normalize_reference(pick: &Value, active: &Value) -> Value {
    let mut pick = pick.clone();
    let kind = match pick["type"].as_str() {
        Some("sketch_point") => "point",
        Some("sketch_curve") => "curve",
        _ => return pick,
    };
    if active.is_null() {
        return pick;
    }
    pick["type"] = json!(format!("external_sketch_{kind}"));
    // Never override an explicit owner supplied by the host or API.
    if pick["sketch"].is_null() {
        pick["sketch"] = active.clone();
    }
    pick
}

pub fn fields(entry: &str, values: &Value) -> Result<Value, Error> {
    if !matches!(
        entry,
        "gear" | "belt" | "pulley" | "internal" | "rack" | "distance" | "edit"
    ) {
        return Ok(json!({}));
    }
    if let Some(id) = values["object_id"].as_str().filter(|s| !s.is_empty()) {
        let storage = call("storage.get", json!({}))?;
        let saved = &storage["document"]["objects"][id];
        let mut patches = json!({});
        for key in ["center", "pitch_line", "start", "back", "line"] {
            if values.get(key).is_none() {
                if let Some(v) = saved["params"].get(key) {
                    patches[key] = json!({"default":v});
                }
            }
        }
        return Ok(patches);
    }
    let doc = call("document.inspect", json!({}))?;
    let active = &doc["active_sketch"];
    let mut points = Vec::new();
    let mut curves = Vec::new();
    for s in doc["selection"].as_array().into_iter().flatten() {
        let t = s["type"].as_str().unwrap_or("");
        let (kind, out) = match t {
            "sketch_point" | "external_sketch_point" => ("point", &mut points),
            "sketch_curve" | "external_sketch_curve" => ("curve", &mut curves),
            _ => continue,
        };
        let owner = if t.starts_with("external_") {
            s["sketch"].clone()
        } else {
            active.clone()
        };
        if owner.is_null() || (!active.is_null() && owner != *active) {
            continue;
        }
        if !doc["sketches"]
            .as_array()
            .is_some_and(|ss| ss.iter().any(|x| x["id"] == owner))
        {
            continue;
        }
        let Some(id) = s["id"].as_str() else { continue };
        let prefix = format!("{owner}:");
        let id = id.strip_prefix(&prefix).unwrap_or(id);
        out.push(json!({"type":format!("external_sketch_{kind}"),"sketch":owner,"id":id}));
    }
    let mut patches = json!({});
    let keys = if entry == "rack" {
        vec!["pitch_line", "start", "back"]
    } else if entry == "distance" {
        vec!["line"]
    } else {
        vec![if entry == "edit" { "object" } else { "center" }]
    };
    for key in keys {
        if let Some(pick) = values
            .get(key)
            .and_then(Value::as_array)
            .and_then(|p| p.first())
        {
            let pick = normalize_reference(pick, active);
            let name = |id: &Value| {
                doc["sketches"]
                    .as_array()
                    .and_then(|ss| ss.iter().find(|s| s["id"] == *id))
                    .and_then(|s| s["name"].as_str())
                    .unwrap_or("unknown")
            };
            let hint = if active.is_null() {
                format!(
                    "Sketch: {}. The selected reference's existing sketch will be opened when needed.",
                    name(&pick["sketch"])
                )
            } else if pick["sketch"] == *active {
                format!("Active sketch: {}.", name(active))
            } else {
                format!(
                    "Reference: {}. Active sketch: {}. Cancel and edit {} before reopening this command.",
                    name(&pick["sketch"]),
                    name(active),
                    name(&pick["sketch"])
                )
            };
            patches[key] = json!({"hint":hint});
            continue;
        }
        let chosen = match key {
            "object" if points.len() + curves.len() == 1 => {
                points.first().or_else(|| curves.first())
            }
            "center" if points.len() == 1 => Some(&points[0]),
            "line" | "pitch_line" if curves.len() == 1 => Some(&curves[0]),
            "start" if points.len() == 2 => Some(&points[0]),
            "back" if points.len() == 2 => Some(&points[1]),
            _ => None,
        };
        patches[key] = if let Some(p) = chosen {
            json!({"default":[p],"hint":"From the sketch preselection. Select another reference in the field when the host permits, or Cancel and reselect."})
        } else {
            json!({"hint":"Select a point or line in the sketch to use. If the active sketch prevents picking, finish it first; the chosen reference will reopen its existing sketch."})
        };
    }
    Ok(patches)
}

impl crate::exports::craft::plugin::dialog_provider::Guest for crate::Plugin {
    fn update_fields(entry: String, values: String) -> Result<String, Error> {
        let values: Value =
            serde_json::from_str(&values).map_err(|e| crate::invalid("values", e))?;
        Ok(fields(&entry, &values)?.to_string())
    }
}
