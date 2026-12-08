//! One ordinary driving dimension, matching Fusion's Length Constraint.
use crate::{Error, call, dialog, inputs, invalid};
use serde_json::{Value, json};

fn centre_distance(
    pitch: f64,
    belt: f64,
    one: f64,
    two: f64,
    adjustment: f64,
) -> Result<f64, Error> {
    let free = belt - (one + two) / 2.;
    let discriminant = free * free - 2. * ((two - one) / std::f64::consts::PI).powi(2);
    if free <= 0. || discriminant < 0. {
        return Err(invalid(
            "belt_teeth",
            "The belt is too short for these pulleys",
        ));
    }
    let base = pitch / 4. * (free + discriminant.sqrt());
    let minimum = pitch * (one + two) / (2. * std::f64::consts::PI);
    if base < minimum {
        return Err(invalid(
            "belt_teeth",
            "The pulley pitch circles would overlap",
        ));
    }
    let result = base + adjustment;
    if !result.is_finite() || result <= 0. || result < minimum {
        return Err(invalid(
            "adjustment",
            "Length Adjustment places the pulley pitch circles too close together",
        ));
    }
    Ok(result)
}

pub fn run(params: Value) -> Result<Value, Error> {
    if !params.is_object() {
        return Err(invalid("params", "Expected an object"));
    }
    let input = inputs::read("length", params)?;
    let v = &input.values;
    let centre = centre_distance(
        v["pitch"],
        v["belt_teeth"],
        v["wheel_one_teeth"],
        v["wheel_two_teeth"],
        v["adjustment"],
    )?;
    let doc = call("document.inspect", json!({}))?;
    let picks = input.params["line"]
        .as_array()
        .filter(|p| p.len() == 1)
        .ok_or_else(|| invalid("line", "Select exactly one straight sketch line"))?;
    let pick = dialog::normalize_reference(&picks[0], &doc["active_sketch"]);
    let target = &pick["sketch"];
    if pick["type"] != "external_sketch_curve"
        || target.is_null()
        || !doc["sketches"]
            .as_array()
            .is_some_and(|s| s.iter().any(|s| s["id"] == *target))
    {
        return Err(invalid("line", "Select a line in an existing 2D sketch"));
    }
    if !doc["active_sketch"].is_null() && doc["active_sketch"] != *target {
        return Err(invalid("line", "Select a line in the active sketch"));
    }
    let id = pick["id"]
        .as_str()
        .ok_or_else(|| invalid("line", "Invalid line reference"))?;
    let prefix = format!("{target}:");
    let id = id.strip_prefix(&prefix).unwrap_or(id);
    let sketch = call("sketch.inspect", json!({"sketch":target}))?;
    let (a, b, pa, pb) = crate::backend::line_ends(&sketch, id)?;
    let curves = sketch["curves"].as_array().unwrap();
    let index = curves.iter().position(|c| c["id"] == id).unwrap();
    let curve = &curves[index];
    let points = sketch["points"].as_array().unwrap();
    let ai = points.iter().position(|p| p["id"] == a).unwrap();
    let bi = points.iter().position(|p| p["id"] == b).unwrap();
    if curve["fixed"] == true
        || (points[ai]["fixed"] == true && points[bi]["fixed"] == true)
        || !curve["link"].is_null()
        || !points[ai]["link"].is_null()
        || !points[bi]["link"].is_null()
    {
        return Err(invalid(
            "line",
            "Choose a locally drawn line whose length is free to change",
        ));
    }
    if (pa[0] - pb[0]).hypot(pa[1] - pb[1]) <= 1e-6 {
        return Err(invalid("line", "Choose a nonzero-length line"));
    }
    let mut existing = None;
    for c in sketch["constraints"].as_array().into_iter().flatten() {
        let endpoints = (c["p"] == ai && c["q"] == bi) || (c["p"] == bi && c["q"] == ai);
        if c["param"].as_str().is_none() {
            continue;
        }
        if (c["type"] == "length" && c["l"] == index) || (c["type"] == "distance" && endpoints) {
            existing = c["param"].as_str();
        } else if endpoints && matches!(c["type"].as_str(), Some("distance_x" | "distance_y")) {
            return Err(invalid(
                "line",
                "Remove the horizontal/vertical endpoint dimension first; an aligned length dimension is required",
            ));
        }
    }
    let e = &input.expressions;
    let free = format!(
        "(({})-(({})+({}))/2)",
        e["belt_teeth"], e["wheel_one_teeth"], e["wheel_two_teeth"]
    );
    let delta = format!(
        "((({})-({}))/PI)",
        e["wheel_two_teeth"], e["wheel_one_teeth"]
    );
    let expression = format!(
        "(10 mm)*(({})/4*({free}+sqrt({free}*{free}-2*{delta}*{delta}))+({}))",
        e["pitch"], e["adjustment"]
    );
    if doc["active_sketch"].is_null() {
        call("sketch.edit", json!({"sketch":target}))?;
    }
    let dimension = if let Some(param) = existing {
        call("parameters.change", json!({"changes":{param:expression}}))?;
        json!(param)
    } else {
        call(
            "sketch.dimension",
            json!({"entities":[id],"type":"length","value":expression,"scale_sketch":false}),
        )?["param"]
            .clone()
    };
    Ok(
        json!({"line":id,"dimension":dimension,"centre_distance_mm":centre*10.,"expression":expression,"reused":existing.is_some()}),
    )
}
