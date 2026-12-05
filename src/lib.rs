mod timing_pitch;
wit_bindgen::generate!({ path: "wit", world: "command-dialog-plugin" });
#[rustfmt::skip]
mod generated;
mod backend;
mod dialog;
mod inputs;
mod model;
use craft::plugin::types::{FieldFailure, PluginError};
use craft::plugin::{commands, forms};
use exports::craft::plugin::entry::Guest;
use serde_json::{Value, json};
pub type Error = PluginError;
pub fn invalid(field: &str, reason: impl ToString) -> Error {
    Error::InvalidInput(FieldFailure {
        field: field.into(),
        reason: reason.to_string(),
    })
}
pub fn call(command: &str, args: Value) -> Result<Value, Error> {
    let reply = commands::run(command, &args.to_string())?;
    serde_json::from_str(&reply).map_err(|e| invalid(command, e))
}
struct Plugin;
impl Guest for Plugin {
    fn execute(entry: String, params: String) -> Result<String, Error> {
        let p: Value = serde_json::from_str(&params).map_err(|e| invalid("params", e))?;
        let result = match entry.as_str() {
            "gear" | "rack" | "internal" | "belt" | "pulley" | "distance" => {
                backend::run(&entry, p)?
            }
            "objects" => call("storage.get", json!({}))?["document"]["objects"].clone(),
            "edit" => {
                let data = call("storage.get", json!({}))?;
                let objects = data["document"]["objects"]
                    .as_object()
                    .ok_or_else(|| invalid("object", "No SketchedGears objects in this design"))?;
                let pick = p["object"]
                    .as_array()
                    .filter(|ps| ps.len() == 1)
                    .and_then(|ps| ps.first())
                    .ok_or_else(|| {
                        invalid(
                            "object",
                            "Select one object's centre/start point or master contour",
                        )
                    })?;
                let doc = call("document.inspect", json!({}))?;
                let pick = dialog::normalize_reference(pick, &doc["active_sketch"]);
                if !doc["active_sketch"].is_null() && pick["sketch"] != doc["active_sketch"] {
                    return Err(invalid("object", "Select the object in the active sketch"));
                }
                let id = pick["id"]
                    .as_str()
                    .ok_or_else(|| invalid("object", "Invalid geometry reference"))?;
                let matches: Vec<_> = objects
                    .iter()
                    .filter(|(_, o)| {
                        o["sketch"] == pick["sketch"]
                            && (o["anchor"] == id
                                || o["geometry"]["line"] == id
                                || ["points", "master_curves"].iter().any(|k| {
                                    o["geometry"][k]
                                        .as_array()
                                        .is_some_and(|xs| xs.iter().any(|x| x == id))
                                }))
                    })
                    .collect();
                if matches.len() != 1 {
                    return Err(invalid(
                        "object",
                        if matches.is_empty() {
                            "No SketchedGears object matches this reference"
                        } else {
                            "Several objects share this point; select a master contour instead"
                        },
                    ));
                }
                let (name, object) = matches[0];
                let mut params = backend::live_params(object)?;
                params["object_id"] = json!(name);
                forms::open(object["kind"].as_str().unwrap(), &params.to_string())?;
                json!({"editing":name})
            }
            _ => return Err(invalid("entry", "Unknown command")),
        };
        Ok(result.to_string())
    }
}
export!(Plugin);
