use crate::{Error, invalid};
use std::collections::BTreeMap;

pub struct Node {
    pub key: &'static str,
    pub expression: &'static str,
    pub value: f64,
}
pub type Pair = (&'static str, &'static str);
pub struct Model {
    pub nodes: Vec<Node>,
    pub points: Vec<Pair>,
    pub helpers: Vec<Pair>,
    pub back: Vec<Pair>,
    pub outer: bool,
}
impl Model {
    pub fn value(&self, key: &str) -> f64 {
        self.nodes.iter().find(|n| n.key == key).unwrap().value
    }
    pub fn validate(&self, kind: &str, v: &BTreeMap<String, f64>) -> Result<(), Error> {
        if self.nodes.iter().any(|n| !n.value.is_finite()) {
            return Err(invalid("geometry", "Inputs produce undefined geometry"));
        }
        if matches!(kind, "gear" | "internal") {
            let root = self.value(if kind == "gear" { "base_a" } else { "root_a" });
            let tip = self.value("tip_a");
            if tip <= 0. {
                return Err(invalid("backlash", "No tooth thickness remains at the tip"));
            }
            if root <= 0. || root >= std::f64::consts::PI / v["teeth"] {
                return Err(invalid(
                    "pressure_angle",
                    "Tooth roots do not fit inside their sector",
                ));
            }
            if v["fillet"] >= self.value("fillet_limit") {
                return Err(invalid(
                    "fillet",
                    format!(
                        "Root fillet must be below {:.6} mm",
                        self.value("fillet_limit") * 10.
                    ),
                ));
            }
        }
        if kind == "rack" {
            let t = self.value("tooth_thickness");
            let a = v["pressure_angle"].tan();
            if t - 2. * v["module"] * a <= 1e-6
                || self.value("linear_pitch") - t - 2. * self.value("dedendum") * a <= 1e-6
            {
                return Err(invalid(
                    "pressure_angle",
                    "Rack tips or root gaps have no width",
                ));
            }
        }
        Ok(())
    }
}

/// Token-aware substitution: generated identifiers only, no evaluation of user code.
pub fn substitute(s: &str, mut lookup: impl FnMut(&str) -> Option<String>) -> String {
    let mut out = String::new();
    let chars: Vec<char> = s.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        if chars[i].is_ascii_alphabetic() || chars[i] == '_' {
            let start = i;
            i += 1;
            while i < chars.len() && (chars[i].is_ascii_alphanumeric() || chars[i] == '_') {
                i += 1;
            }
            let token: String = chars[start..i].iter().collect();
            out.push_str(&lookup(&token).unwrap_or(token));
        } else {
            out.push(chars[i]);
            i += 1;
        }
    }
    out
}

pub struct Compiler<'a> {
    model: &'a Model,
    pub refs: BTreeMap<String, String>,
}
impl<'a> Compiler<'a> {
    pub fn new(model: &'a Model, refs: BTreeMap<String, String>) -> Self {
        Self { model, refs }
    }
    pub fn expression(&self, key: &str) -> String {
        if let Some(s) = self.refs.get(key) {
            return s.clone();
        }
        let n = self
            .model
            .nodes
            .iter()
            .find(|n| n.key == key)
            .expect("generated node exists");
        substitute(n.expression, |t| {
            if self.model.nodes.iter().any(|n| n.key == t) {
                Some(format!("({})", self.expression(t)))
            } else {
                None
            }
        })
    }
}
