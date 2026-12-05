//! Timing form expressions; stored geometry remains module-based.
pub fn is_timing(kind: &str) -> bool {
    matches!(kind, "belt" | "pulley" | "distance")
}

pub fn module_from_pitch(text: &str) -> String {
    format!("({text}) / PI")
}

pub fn pitch_from_module(text: &str) -> String {
    if let Some(inner) = text.strip_prefix('(').and_then(|s| s.strip_suffix(") / PI")) {
        let mut depth = 0_i32;
        let balanced = inner.chars().all(|c| {
            if c == '(' { depth += 1; }
            if c == ')' { depth -= 1; }
            depth >= 0
        }) && depth == 0;
        if balanced { return inner.to_owned(); }
    }
    format!("({text}) * PI")
}

#[cfg(test)]
mod pitch_tests {
    use super::*;
    #[test]
    fn source_roundtrip_and_legacy_modules() {
        assert_eq!(pitch_from_module(&module_from_pitch("DrivePitch")), "DrivePitch");
        assert_eq!(pitch_from_module("GearModule"), "(GearModule) * PI");
        assert_eq!(pitch_from_module("(A) + (B) / PI"), "((A) + (B) / PI) * PI");
    }
}
