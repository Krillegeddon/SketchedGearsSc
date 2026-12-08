use crate::{Error, call, invalid};
use serde_json::{Value, json};
use std::collections::BTreeMap;

#[derive(Clone, Copy)]
pub struct Spec {
    pub key: &'static str,
    pub default: f64,
    pub unit: &'static str,
}
pub fn specs(kind: &str) -> Vec<Spec> {
    let s = |key, default, unit| Spec { key, default, unit };
    match kind {
        "gear" => vec![
            s("teeth", 24., ""),
            s("module", 1., "mm"),
            s("fillet", 0.15, "mm"),
            s("pressure_angle", 20., "deg"),
            s("backlash", 0., "mm"),
        ],
        "internal" => vec![
            s("teeth", 64., ""),
            s("module", 1., "mm"),
            s("fillet", 0.15, "mm"),
            s("pressure_angle", 20., "deg"),
            s("backlash", 0., "mm"),
            s("back_thickness", 2., "mm"),
        ],
        "rack" => vec![
            s("teeth", 8., ""),
            s("module", 1., "mm"),
            s("pressure_angle", 20., "deg"),
            s("backlash", 0., "mm"),
            s("height", 4., "mm"),
        ],
        "belt" => vec![
            s("teeth", 64., ""),
            s("module", 5. / std::f64::consts::PI, "mm"),
            s("thickness", 2., "mm"),
            s("tooth_height", 1.2, "mm"),
        ],
        "pulley" => vec![
            s("teeth", 12., ""),
            s("clearance", 0.1, "mm"),
            s("module", 5. / std::f64::consts::PI, "mm"),
            s("thickness", 2., "mm"),
            s("tooth_height", 1.2, "mm"),
        ],
        "length" => vec![
            s("pitch", 5., "mm"),
            s("belt_teeth", 64., ""),
            s("wheel_one_teeth", 12., ""),
            s("wheel_two_teeth", 24., ""),
            s("adjustment", 0., "mm"),
        ],
        _ => unreachable!(),
    }
}
pub struct Inputs {
    pub values: BTreeMap<String, f64>,
    pub expressions: BTreeMap<String, String>,
    pub params: Value,
}
pub use crate::timing_pitch::{is_timing, module_from_pitch, pitch_from_module};

pub fn read(kind: &str, mut params: Value) -> Result<Inputs, Error> {
    if is_timing(kind) {
        if let Some(pitch) = params.get("pitch").filter(|p| !p.is_null()) {
            if !pitch.is_string() && !pitch.is_number() {
                return Err(invalid("pitch", "Expected a number or pitch expression"));
            }
            let text = pitch.as_str().map(str::to_owned).unwrap_or(pitch.to_string());
            params["module"] = json!(module_from_pitch(&text));
        }
    }
    let mut values: BTreeMap<String, f64> = BTreeMap::new();
    let mut expressions = BTreeMap::new();
    for spec in specs(kind) {
        let display_key = if spec.key == "module" && is_timing(kind) && params.get("pitch").is_some() {
            "pitch"
        } else { spec.key };
        let raw = params
            .get(spec.key)
            .filter(|v| !v.is_null())
            .cloned()
            .unwrap_or(json!(spec.default));
        if !raw.is_string() && !raw.is_number() {
            return Err(invalid(
                display_key,
                "Expected a number or SolidCraft expression",
            ));
        }
        let text = raw.as_str().map(str::to_owned).unwrap_or(raw.to_string());
        // Evaluate without an implied length unit, then apply our explicit field unit.
        let r = call("expr.evaluate", json!({"expression":text}))?;
        if r["ok"] != true || !r["defines"].is_null() {
            return Err(invalid(
                display_key,
                r["error"]
                    .as_str()
                    .unwrap_or("Use a value or parameter reference, not a parameter assignment"),
            ));
        }
        let value = r["value"]
            .as_f64()
            .ok_or_else(|| invalid(display_key, "Expected numeric expression"))?;
        let actual = r["kind"].as_str().unwrap_or("");
        let (value, expression) = match (spec.unit, actual) {
            ("mm", "length") => (value / 10., format!("({text})/(1 cm)")),
            ("mm", "unitless") => (value / 10., format!("({text})/10")),
            ("deg", "angle") => (value, format!("({text})/(1 rad)")),
            ("deg", "unitless") => (value.to_radians(), format!("({text})*PI/180")),
            ("", "unitless") => (value, format!("({text})")),
            _ => {
                return Err(invalid(
                    display_key,
                    format!("Expected {}, got {actual}", spec.unit),
                ));
            }
        };
        if !value.is_finite() {
            return Err(invalid(display_key, "Value must be finite"));
        }
        values.insert(spec.key.into(), value);
        expressions.insert(spec.key.into(), expression);
        params[spec.key] = json!(text);
    }
    let get = |k: &str| values[k];
    for (key, value) in &values {
        let display_key = if key == "module" && is_timing(kind) && params.get("pitch").is_some() {
            "pitch"
        } else { key.as_str() };
        if key.ends_with("teeth") || key == "teeth" {
            let min = if kind == "rack" { 1. } else { 8. };
            let max = if matches!(kind, "gear" | "internal" | "rack") {
                128.
            } else {
                512.
            };
            let (min, max) = if kind == "length" { (1., f64::INFINITY) } else { (min, max) };
            if value.fract() != 0. || *value < min || *value > max {
                return Err(invalid(
                    display_key,
                    format!("Tooth count must be an integer from {min} to {max}"),
                ));
            }
        } else if key == "adjustment" {
            // Signed centre-distance adjustment; finiteness was checked above.
        } else if matches!(key.as_str(), "backlash" | "clearance") {
            if *value < 0. {
                return Err(invalid(display_key, "Must be zero or greater"));
            }
        } else if *value <= 0. {
            return Err(invalid(display_key, "Must be greater than zero"));
        }
    }
    if matches!(kind, "gear" | "internal" | "rack")
        && get("pressure_angle") >= std::f64::consts::FRAC_PI_4
    {
        return Err(invalid(
            "pressure_angle",
            "Must be greater than 0 and below 45 degrees",
        ));
    }
    if kind == "internal" && get("teeth") <= 2. / (1. - get("pressure_angle").cos()) {
        return Err(invalid(
            "teeth",
            "Internal tooth tips must be outside the base circle; increase tooth count or pressure angle",
        ));
    }
    if matches!(kind, "belt" | "pulley") {
        let width = 0.53 * std::f64::consts::PI * get("module");
        if width - 2. * get("tooth_height") * 20_f64.to_radians().tan() <= 1e-6 {
            return Err(invalid(
                "tooth_height",
                "No width remains at the trapezoidal tooth tip",
            ));
        }
        let c = if kind == "pulley" {
            get("clearance")
        } else {
            0.
        };
        if get("module") * get("teeth") / 2. - get("thickness") / 2. - get("tooth_height") - c
            <= 1e-6
        {
            return Err(invalid("teeth", "Timing profile reaches its centre"));
        }
        if std::f64::consts::PI * get("module") - width - 2. * c <= 1e-6 {
            return Err(invalid(
                "clearance",
                "No material remains between pulley grooves",
            ));
        }
    }
    Ok(Inputs {
        values,
        expressions,
        params,
    })
}
