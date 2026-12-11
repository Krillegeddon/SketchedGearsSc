use crate::{
    Error, call, generated,
    inputs::{self, Inputs},
    invalid,
    model::{Compiler, Model, Pair},
};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};

type Point = [f64; 2];
fn selected(p: &Value, key: &str) -> Option<Value> {
    p.get(key)?.as_array()?.first().cloned()
}
fn point_at(inspect: &Value, id: &str) -> Result<Point, Error> {
    let p = inspect["points"]
        .as_array()
        .and_then(|ps| ps.iter().find(|p| p["id"] == id))
        .ok_or_else(|| invalid("selection", format!("Point {id} no longer exists")))?;
    Ok([p["at"][0].as_f64().unwrap(), p["at"][1].as_f64().unwrap()])
}
pub(crate) fn line_ends(
    inspect: &Value,
    id: &str,
) -> Result<(String, String, Point, Point), Error> {
    let c = inspect["curves"]
        .as_array()
        .and_then(|cs| cs.iter().find(|c| c["id"] == id))
        .ok_or_else(|| invalid("selection", "Selected curve no longer exists"))?;
    if c["type"] != "line" {
        return Err(invalid("selection", "Select a straight sketch line"));
    }
    let a = c["start"]
        .as_str()
        .ok_or_else(|| invalid("line", "Missing start point"))?
        .to_owned();
    let b = c["end"]
        .as_str()
        .ok_or_else(|| invalid("line", "Missing end point"))?
        .to_owned();
    let pa = point_at(inspect, &a)?;
    let pb = point_at(inspect, &b)?;
    Ok((a, b, pa, pb))
}
#[derive(Clone)]
struct Frame {
    origin: String,
    x: [String; 2],
    y: [String; 2],
    direction: Point,
    rack_direction: Option<String>,
    rack_sign: f64,
}
impl Frame {
    fn radial(origin: String, _at: Point) -> Self {
        Self {
            origin,
            x: ["1".into(), "0".into()],
            y: ["0".into(), "1".into()],
            direction: [1., 0.],
            rack_direction: None,
            rack_sign: 1.,
        }
    }
    fn place(&self, x: &str, y: &str) -> [String; 2] {
        std::array::from_fn(|i| {
            format!(
                "{}.{} + (10 mm)*(({x})*({})+({y})*({}))",
                self.origin,
                if i == 0 { "x" } else { "y" },
                self.x[i],
                self.y[i]
            )
        })
    }
}
fn create_point(id: &str, at: Value) -> Result<String, Error> {
    Ok(
        call("sketch.point", json!({"id":id,"point":at,"connect":false}))?["point"]
            .as_str()
            .unwrap()
            .into(),
    )
}
fn input_dimensions(
    input: &Inputs,
    kind: &str,
    origin: &str,
    driven_height: bool,
) -> Result<(Value, BTreeMap<String, String>), Error> {
    let mut records = json!({});
    let mut refs = BTreeMap::new();
    for (i, s) in inputs::specs(kind).iter().enumerate() {
        if s.key == "height" && driven_height {
            let id = create_point(
                &format!("{}_depth", input.params["name"].as_str().unwrap()),
                json!([
                    format!("{origin}.x + (1 mm)*({})", input.expressions["height"]),
                    format!("{origin}.y")
                ]),
            )?;
            records[s.key] = json!({"point":id});
            refs.insert(s.key.into(), format!("({id}.x-{origin}.x)/(1 mm)"));
            continue;
        }
        let offset = 0.1 * (i + 1) as f64;
        let expression = format!("{offset:0.17} mm + (0.1 mm)*({})", input.expressions[s.key]);
        let circle = call(
            "sketch.circle.center",
            json!({"center":origin,"radius":(offset+0.1*input.values[s.key])/2.,"construction":true,"connect":false}),
        )?;
        let curve = circle["curves"][0].as_str().unwrap();
        let dim = call(
            "sketch.dimension",
            json!({"entities":[curve],"type":"diameter","value":expression,"scale_sketch":false}),
        )?;
        let param = dim["param"].as_str().unwrap();
        records[s.key] =
            json!({"param":param,"offset":offset,"curve":curve,"expression":expression});
        refs.insert(
            s.key.into(),
            format!("({param}-({offset:0.17} mm))/(0.1 mm)"),
        );
    }
    Ok((records, refs))
}
fn shape(kind: &str, input: &Inputs) -> Result<Model, Error> {
    let v = &input.values;
    let m = match kind {
        "gear" => generated::gear(v),
        "internal" => generated::internal(v),
        "rack" => generated::rack(v),
        "belt" => generated::belt(v),
        "pulley" => generated::pulley(v),
        _ => unreachable!(),
    };
    m.validate(kind, v)?;
    Ok(m)
}
fn emit_shape(
    model: &Model,
    mut c: Compiler,
    kind: &str,
    name: &str,
    frame: &Frame,
    _teeth: f64,
) -> Result<Value, Error> {
    if matches!(kind, "belt" | "pulley") {
        return emit_timing(model, c, name, frame);
    }
    // SolidCraft caps one coordinate expression at 4096 bytes. Materialize
    // long calculation nodes as native helper coordinates before expanding users.
    for (i, node) in model.nodes.iter().enumerate() {
        if c.refs.contains_key(node.key) {
            continue;
        }
        let expression = c.expression(node.key);
        if expression.len() > 350 {
            let id = create_point(
                &format!("{name}_calc{i}"),
                json!([
                    format!("{}.x + (1 mm)*({expression})", frame.origin),
                    format!("{}.y", frame.origin)
                ]),
            )?;
            c.refs.insert(
                node.key.into(),
                format!("({id}.x-{}.x)/(1 mm)", frame.origin),
            );
        }
    }
    let mut pairs: BTreeSet<Pair> = model
        .helpers
        .iter()
        .chain(model.points.iter())
        .chain(model.back.iter())
        .copied()
        .collect();
    let order: BTreeMap<&str, usize> = model
        .nodes
        .iter()
        .enumerate()
        .map(|(i, n)| (n.key, i))
        .collect();
    let mut sorted: Vec<_> = pairs.iter().copied().collect();
    sorted.sort_by_key(|p| order[p.0]);
    let mut points = BTreeMap::new();
    // Bind each completed coordinate pair before compiling the next one. This keeps
    // fillet expressions small and preserves the native dependency graph.
    for (i, pair) in sorted.iter().enumerate() {
        let x = c.expression(pair.0);
        let y = c.expression(pair.1);
        let id = create_point(&format!("{name}_p{i}"), json!(frame.place(&x, &y)))?;
        let dx = format!("({id}.x-{}.x)/(10 mm)", frame.origin);
        let dy = format!("({id}.y-{}.y)/(10 mm)", frame.origin);
        // inverse orthonormal frame: global point back into model coordinates
        c.refs.insert(
            pair.0.into(),
            format!("({dx})*({})+({dy})*({})", frame.x[0], frame.x[1]),
        );
        c.refs.insert(
            pair.1.into(),
            format!("({dx})*({})+({dy})*({})", frame.y[0], frame.y[1]),
        );
        points.insert(*pair, id);
    }
    let chain: Vec<_> = model.points.iter().map(|p| points[p].clone()).collect();
    let line = call(
        "sketch.line",
        json!({"points":chain,"infer":false,"connect":false}),
    )?;
    let curves = line["created"]["curves"].clone();
    if kind == "rack" {
        {
            let mut args = json!({"entities":curves,"count":c.expression("teeth"),"spacing":format!("(10 mm)*({})",c.expression("linear_pitch")),"dir":frame.direction});
            if let Some(line) = &frame.rack_direction {
                args.as_object_mut().unwrap().remove("dir");
                args["direction"] = json!(line);
                args["spacing"] = json!(format!(
                    "(10 mm)*({})*{}",
                    c.expression("linear_pitch"),
                    frame.rack_sign
                ));
            }
            call("sketch.pattern.rectangular", args)?;
        }
        let last = points[model.points.last().unwrap()].clone();
        // Use the calculated total-end point, then the back corners, then the
        // first root point. The patterned endpoint coincides geometrically.
        call(
            "sketch.line",
            json!({"points":[points[&model.back[2]],points[&model.back[1]],points[&model.back[0]],points[&model.points[0]]],"infer":false,"connect":true}),
        )?;
        let _ = last;
    } else {
        let z = c.expression("teeth");
        call(
            "sketch.pattern.circular",
            json!({"entities":curves,"center":frame.origin,"count":z}),
        )?;
        let pitch = format!("(10 mm)*({})", c.expression("rp"));
        call(
            "sketch.circle.center",
            json!({"center":frame.origin,"radius":pitch,"construction":true,"connect":false}),
        )?;
        if model.outer {
            call(
                "sketch.circle.center",
                json!({"center":frame.origin,"radius":format!("(10 mm)*({})",c.expression("outer_radius")),"connect":false}),
            )?;
        }
    }
    pairs.clear();
    Ok(
        json!({"master_curves":curves,"points":points.values().collect::<Vec<_>>(),"pitch_diameter_mm":if kind=="rack" {0.}else{20.*model.value("rp")}}),
    )
}

/// Keep placement in the solver's constraint graph. Coordinate expressions are
/// evaluated before solving and behave as absolute fixes during that solve; a
/// pattern can move a free centre underneath them. Relative dimensions instead
/// let the centre, master tooth and all pattern instances translate together.
fn emit_timing(model: &Model, mut c: Compiler, name: &str, frame: &Frame) -> Result<Value, Error> {
    let draw = call;
    let inspect = draw("sketch.inspect", json!({}))?;
    let origin = point_at(&inspect, &frame.origin)?;
    let point = |id: &str, at: Value| -> Result<String, Error> {
        Ok(
            draw("sketch.point", json!({"id":id,"point":at,"connect":false}))?["point"]
                .as_str()
                .unwrap()
                .into(),
        )
    };
    let contour = |points: &[String]| -> Result<Value, Error> {
        let mut curves = Vec::new();
        for (start, end, arc) in [(0, 1, false), (1, 2, true), (2, 3, false), (3, 4, true)] {
            let reply = if arc {
                draw(
                    "sketch.arc.center_point",
                    json!({"center":frame.origin,
                    "start":points[start],"end":points[end],"connect":false}),
                )?
            } else {
                draw(
                    "sketch.line",
                    json!({"points":[points[start],points[end]],
                    "infer":false,"connect":false}),
                )?
            };
            curves.extend(
                reply["created"]["curves"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .cloned(),
            );
        }
        Ok(json!(curves))
    };
    let mut points = Vec::new();
    for (i, pair) in model.points.iter().enumerate() {
        // All five master corners stay in the positive quadrant over the
        // supported range, so both native dimensions remain positive.
        let id = point(
            &format!("{name}_p{i}"),
            json!([
                origin[0] + 10. * model.value(pair.0),
                origin[1] + 10. * model.value(pair.1)
            ]),
        )?;
        for (axis, key) in [("horizontal", pair.0), ("vertical", pair.1)] {
            // The arc itself determines the positive Y of its end from the
            // start radius and end X. Avoid redundant radius equations.
            if axis == "vertical" && matches!(i, 2 | 4) {
                continue;
            }
            let dimension = draw(
                "sketch.dimension",
                json!({"entities":[frame.origin,id],"type":axis,
                    "value":format!("(10 mm)*({})",c.expression(key)),"scale_sketch":false}),
            )?;
            c.refs.insert(
                key.into(),
                format!("({})/(10 mm)", dimension["param"].as_str().unwrap()),
            );
        }
        points.push(id);
    }
    let curves = contour(&points)?;
    let z = c.expression("teeth");
    // An independent +X reference lets the two interleaved patterns remain
    // separate solver groups when the centre is constrained. Referencing the
    // first tooth's spokes would couple both sets of copies through angles.
    let axis_point = point(&format!("{name}_axis"), json!([origin[0] + 1., origin[1]]))?;
    for (axis, value) in [("horizontal", "1 mm"), ("vertical", "0 mm")] {
        draw(
            "sketch.dimension",
            json!({"entities":[frame.origin,axis_point],
            "type":axis,"value":value,"scale_sketch":false}),
        )?;
    }
    let axis = draw(
        "sketch.line",
        json!({"points":[axis_point,frame.origin],
        "construction":true,"infer":false,"connect":false}),
    )?["created"]["curves"][0]
        .clone();
    // Place the second seed through a radius and a relative angle. Cartesian
    // distances are unsigned in the host and lose their side at the eight-
    // tooth boundary. The angular step stays strictly between zero and 180.
    let initial_angle = 2. * std::f64::consts::PI / model.value("teeth");
    let mut second_points = Vec::new();
    for (i, pair) in model.points.iter().enumerate() {
        let x = c.expression(pair.0);
        let y = c.expression(pair.1);
        let px = model.value(pair.0);
        let py = model.value(pair.1);
        let id = point(
            &format!("{name}_second{i}"),
            json!([
                origin[0] + 10. * (px * initial_angle.cos() - py * initial_angle.sin()),
                origin[1] + 10. * (px * initial_angle.sin() + py * initial_angle.cos())
            ]),
        )?;
        let spokes = draw(
            "sketch.line",
            json!({"points":[frame.origin,id],
            "construction":true,"infer":false,"connect":false}),
        )?;
        let spokes = spokes["created"]["curves"].as_array().unwrap();
        if !matches!(i, 2 | 4) {
            draw(
                "sketch.dimension",
                json!({"entities":[spokes[0]],"type":"length",
            "value":format!("(10 mm)*sqrt(({x})*({x})+({y})*({y}))"),"scale_sketch":false}),
            )?;
        }
        draw(
            "sketch.dimension",
            json!({"entities":[axis,spokes[0]],"type":"angle",
            "value":format!("(180-360/({z})) * (1 deg)-atan(({y})/({x}))"),"scale_sketch":false}),
        )?;
        second_points.push(id);
    }
    let second = contour(&second_points)?;
    for (entities, count) in [
        (curves.clone(), format!("ceil(({z})/2)")),
        (second.clone(), format!("floor(({z})/2)")),
    ] {
        draw(
            "sketch.pattern.circular",
            json!({"entities":entities,"center":frame.origin,
            "count":count,"angle":format!("(({count})-1)*720/({z}) * (1 deg)")}),
        )?;
    }
    {
        draw(
            "sketch.circle.center",
            json!({"center":frame.origin,
        "radius":format!("(10 mm)*({})",c.expression("rp")),"construction":true,"connect":false}),
        )?;
        if model.outer {
            draw(
                "sketch.circle.center",
                json!({"center":frame.origin,
            "radius":format!("(10 mm)*({})",c.expression("outer_radius")),"connect":false}),
            )?;
        }
    }
    Ok(
        json!({"master_curves":curves,"points":points,"pitch_diameter_mm":20.*model.value("rp"),
        "placement":"four_curve_timing_v1"}),
    )
}
fn update_inputs(input: &Inputs, records: &mut Value) -> Result<(), Error> {
    let mut changes = json!({});
    for (key, expression) in &input.expressions {
        let r = &records[key];
        if r.get("source_expression").is_some() {
            continue;
        }
        let param = r["param"]
            .as_str()
            .ok_or_else(|| invalid("object", "Stored input dimension is missing"))?
            .to_owned();
        let offset = r["offset"].as_f64().unwrap();
        let encoded = format!("{offset:0.17} mm + (0.1 mm)*({expression})");
        if records[key]["expression"] == encoded {
            continue;
        }
        changes[&param] = json!(encoded);
        records[key]["expression"] = json!(encoded);
    }
    if !changes.as_object().unwrap().is_empty() {
        call("parameters.change", json!({"changes":changes}))?;
    }
    Ok(())
}
/// Honour edits made directly to the native carrier dimensions. Keep a saved
/// source expression while its native carrier expression is unchanged.
/// This read path cannot call expr.evaluate: the host classifies that as edit.
pub fn live_params(object: &Value) -> Result<Value, Error> {
    let kind = object["kind"]
        .as_str()
        .ok_or_else(|| invalid("object", "Invalid stored object type"))?;
    let doc = call("document.inspect", json!({}))?;
    let mut params = object["params"].clone();
    for spec in inputs::specs(kind) {
        let record = &object["inputs"][spec.key];
        let Some(param) = record["param"].as_str() else {
            continue;
        };
        let live = doc["params"]
            .as_array()
            .and_then(|ps| ps.iter().find(|p| p["name"] == param))
            .ok_or_else(|| invalid("object", "A stored input dimension was deleted"))?;
        if record.get("expression").is_some() && record["expression"] == live["expression"] {
            continue;
        }
        let value = (live["value"]
            .as_f64()
            .ok_or_else(|| invalid("object", "Invalid input dimension value"))?
            - record["offset"].as_f64().unwrap())
            / 0.1;
        {
            let display = match spec.unit {
                "mm" => value * 10.,
                "deg" => value.to_degrees(),
                _ => value,
            };
            params[spec.key] = json!(format!("{display:.15}"));
        }
    }
    if inputs::is_timing(kind) {
        let module = params["module"]
            .as_str()
            .map(str::to_owned)
            .unwrap_or_else(|| params["module"].to_string());
        params["pitch"] = json!(inputs::pitch_from_module(&module));
    }
    Ok(params)
}

pub fn run(kind: &str, mut p: Value) -> Result<Value, Error> {
    if !p.is_object() {
        return Err(invalid("params", "Expected an object"));
    }
    let store = call("storage.get", json!({}))?;
    let mut objects = store["document"]["objects"]
        .as_object()
        .cloned()
        .unwrap_or_default();
    if let Some(id) = p["object_id"].as_str().filter(|s| !s.is_empty()) {
        let saved = objects
            .get(id)
            .ok_or_else(|| invalid("object_id", "Object no longer exists"))?;
        let mut merged = live_params(saved)?;
        // Legacy API callers still supply module. Do not let a saved UI pitch
        // override an explicit module update from those callers.
        if p.get("module").is_some() && p.get("pitch").is_none() {
            merged.as_object_mut().unwrap().remove("pitch");
        }
        for (k, v) in p.as_object().unwrap() {
            merged[k] = v.clone();
        }
        p = merged;
    }
    let mut input = inputs::read(kind, p)?;

    let object_id = input.params["object_id"].as_str().unwrap_or("").to_string();
    let doc = call("document.inspect", json!({}))?;
    for key in ["center", "pitch_line", "start", "back"] {
        if let Some(picks) = input.params.get_mut(key).and_then(Value::as_array_mut) {
            for pick in picks {
                *pick = crate::dialog::normalize_reference(pick, &doc["active_sketch"]);
            }
        }
    }
    if !object_id.is_empty() {
        let object = objects
            .get(&object_id)
            .ok_or_else(|| invalid("object_id", "Object no longer exists"))?
            .clone();
        if object["kind"] != kind {
            return Err(invalid("object_id", "Object type cannot be changed"));
        }
        if let Some(record) = object["inputs"]
            .get("height")
            .filter(|r| r.get("source_expression").is_some())
        {
            if input.params["height"] != object["params"]["height"] {
                return Err(invalid(
                    "height",
                    "Back depth is driven by the selected Back Point",
                ));
            }
            let inspect = call("sketch.inspect", json!({"sketch":object["sketch"]}))?;
            let point = point_at(&inspect, record["point"].as_str().unwrap())?;
            let origin = point_at(&inspect, object["anchor"].as_str().unwrap())?;
            input.values.insert("height".into(), point[0] - origin[0]);
        }
        shape(kind, &input)?;
        // Placement and selection belong to the saved object, not editable form values.
        for k in [
            "center",
            "pitch_line",
            "start",
            "back",
            "sketch",
            "center_x",
            "center_y",
            "angle",
            "plane",
        ] {
            if input.params.get(k) != object["params"].get(k) {
                return Err(invalid(
                    k,
                    "Placement is kept when editing; change the original reference geometry instead",
                ));
            }
        }
        if !doc["sketches"]
            .as_array()
            .is_some_and(|ss| ss.iter().any(|s| s["id"] == object["sketch"]))
        {
            return Err(invalid("object_id", "The object's sketch was deleted"));
        }
        if input.params["name"] != object["params"]["name"] {
            return Err(invalid("name", "Object name is kept when editing"));
        }
        let mut updated = object;
        if inputs::is_timing(kind) && updated["geometry"]["placement"] != "four_curve_timing_v1" {
            return Err(invalid(
                "object_id",
                "Create a new timing object to use the four-curve profile",
            ));
        }
        update_inputs(&input, &mut updated["inputs"])?;
        if kind != "rack" {
            updated["geometry"]["pitch_diameter_mm"] =
                json!(input.values["module"] * input.values["teeth"] * 10.);
        }
        updated["params"] = input.params.clone();
        updated["params"]
            .as_object_mut()
            .unwrap()
            .remove("object_id");
        objects.insert(object_id.clone(), updated);
        call("storage.set", json!({"document":{"objects":objects}}))?;
        return Ok(json!({"name":object_id,"kind":kind,"edited":true}));
    }
    // Internal identity only. Every Create run allocates the next free prefix;
    // users no longer need to name objects to avoid overwriting their metadata.
    let base = match kind {
        "gear" => "Gear",
        "rack" => "Rack",
        "belt" => "Belt",
        "pulley" => "Pulley",
        "internal" => "Ring",
        _ => unreachable!(),
    };
    let name = if let Some(name) = input.params["name"].as_str() {
        name.to_string()
    } else {
        let mut i = 1;
        loop {
            let candidate = format!("{base}{i:02}");
            if !objects.keys().any(|k| k.eq_ignore_ascii_case(&candidate)) {
                break candidate;
            }
            i += 1;
        }
    };
    if name.len() > 48
        || !name.chars().next().is_some_and(|c| c.is_ascii_alphabetic())
        || !name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
    {
        return Err(invalid(
            "name",
            "Use a letter followed by letters, digits or underscores (max 48 characters)",
        ));
    }
    if objects.contains_key(&name) {
        return Err(invalid(
            "name",
            "Name is already used; use Edit SketchedGears Object",
        ));
    }
    input.params["name"] = json!(name);
    for key in ["sketch", "plane", "center_x", "center_y", "angle"] {
        if input.params.get(key).is_some() {
            return Err(invalid(
                key,
                "Placement uses selected geometry in the active sketch only",
            ));
        }
    }
    let keys = if kind == "rack" {
        vec!["pitch_line", "start", "back"]
    } else {
        vec!["center"]
    };
    let mut chosen = Vec::new();
    // A selected reference already identifies its owning sketch. Desktop
    // dialogs can run with no active editor (including preview copies).
    // Reopen that existing sketch; never invent a new one or silently switch
    // away from a different sketch that the user is actively editing.
    let target = if doc["active_sketch"].is_null() {
        keys.iter()
            .find_map(|key| {
                selected(&input.params, key)
                    .and_then(|p| p.get("sketch").filter(|s| !s.is_null()).cloned())
            })
            .ok_or_else(|| invalid("sketch", "Select a reference in the sketch to use"))?
    } else {
        doc["active_sketch"].clone()
    };
    if !doc["sketches"]
        .as_array()
        .is_some_and(|ss| ss.iter().any(|s| s["id"] == target))
    {
        return Err(invalid(
            "sketch",
            "The selected reference's sketch no longer exists",
        ));
    }
    for key in &keys {
        let picks = input
            .params
            .get(key)
            .and_then(Value::as_array)
            .ok_or_else(|| invalid(key, "Select exactly one reference in the active sketch"))?;
        if picks.len() != 1 {
            return Err(invalid(
                key,
                "Select exactly one reference in the active sketch",
            ));
        }
        let s = picks[0].clone();
        let expected = if *key == "pitch_line" {
            "external_sketch_curve"
        } else {
            "external_sketch_point"
        };
        if s["type"] != expected || s["id"].as_str().is_none_or(str::is_empty) {
            return Err(invalid(key, "Select valid 2D sketch geometry"));
        }
        if s["sketch"] != target {
            return Err(invalid(
                key,
                format!(
                    "The reference belongs to sketch '{}', but the active sketch is '{}'. Edit the reference's sketch, select the point and reopen this command.",
                    doc["sketches"]
                        .as_array()
                        .and_then(|ss| ss.iter().find(|x| x["id"] == s["sketch"]))
                        .and_then(|x| x["name"].as_str())
                        .unwrap_or("unknown"),
                    doc["sketches"]
                        .as_array()
                        .and_then(|ss| ss.iter().find(|x| x["id"] == target))
                        .and_then(|x| x["name"].as_str())
                        .unwrap_or("unknown")
                ),
            ));
        }
        chosen.push((key.to_string(), s));
    }
    let inspect = if !target.is_null() && !chosen.is_empty() {
        Some(call("sketch.inspect", json!({"sketch":target}))?)
    } else {
        None
    };
    let mut frame = Frame::radial(String::new(), [0., 0.]);
    let mut height_expression = None;
    if let Some(inspect) = &inspect {
        if kind == "rack" && chosen.len() == 3 {
            let id = |key: &str| {
                chosen.iter().find(|(k, _)| k == key).unwrap().1["id"]
                    .as_str()
                    .unwrap()
                    .to_string()
            };
            let (a, b, pa, pb) = line_ends(inspect, &id("pitch_line"))?;
            let start = id("start");
            let back = id("back");
            let ps = point_at(inspect, &start)?;
            let pk = point_at(inspect, &back)?;
            let dx = pb[0] - pa[0];
            let dy = pb[1] - pa[1];
            let len = dx.hypot(dy);
            if len < 1e-6 {
                return Err(invalid("pitch_line", "Pitch line has zero length"));
            }
            let u = [dx / len, dy / len];
            let across = (pk[0] - ps[0]) * (-u[1]) + (pk[1] - ps[1]) * u[0];
            let along = (pk[0] - ps[0]) * u[0] + (pk[1] - ps[1]) * u[1];
            if ((ps[0] - pa[0]) * (-u[1]) + (ps[1] - pa[1]) * u[0]).abs() > 1e-5 {
                return Err(invalid("start", "Start Point must lie on Pitch Line"));
            }
            if across.abs() < 1e-6 || along.abs() < 1e-6 {
                return Err(invalid(
                    "back",
                    "Back Point must be off the pitch line and displaced along it",
                ));
            }
            let sign = along.signum();
            let side = -across.signum();
            let ex = format!("({b}.x-{a}.x)");
            let ey = format!("({b}.y-{a}.y)");
            let norm = format!("sqrt(({ex}/(1 mm))*({ex}/(1 mm))+({ey}/(1 mm))*({ey}/(1 mm)))");
            let ux = format!("({ex}/(1 mm))/({norm})");
            let uy = format!("({ey}/(1 mm))/({norm})");
            frame = Frame {
                origin: start.clone(),
                x: [format!("{sign}*({ux})"), format!("{sign}*({uy})")],
                y: [format!("{}*({uy})", -side), format!("{side}*({ux})")],
                direction: [sign * u[0], sign * u[1]],
                rack_direction: Some(id("pitch_line")),
                rack_sign: sign,
            };
            let height = across.abs() / 10.;
            input.values.insert("height".into(), height);
            input.params["height"] = json!((height * 10.).to_string());
            height_expression = Some(format!(
                "abs((({back}.x-{start}.x)/(10 mm))*(-({uy}))+(({back}.y-{start}.y)/(10 mm))*({ux}))"
            ));
        } else if let Some((_, s)) = chosen.first() {
            let id = s["id"].as_str().unwrap().to_string();
            frame = Frame::radial(id.clone(), point_at(inspect, &id)?);
        }
    }
    if kind == "rack" && input.values["height"] <= 1.25 * input.values["module"] {
        return Err(invalid(
            "height",
            "Back Point must be farther than 1.25 × Module from Pitch Line",
        ));
    }
    let model = shape(kind, &input)?;
    let sketch = call("sketch.edit", json!({"sketch":target}))?["sketch"].clone();
    // A reference rack's depth remains a live coordinate expression through its
    // helper point; ordinary dimension expressions cannot read point coordinates.
    if let Some(e) = &height_expression {
        input.expressions.insert("height".into(), e.clone());
    }
    let (mut records, refs) =
        input_dimensions(&input, kind, &frame.origin, height_expression.is_some())?;
    if let Some(e) = height_expression {
        records["height"]["source_expression"] = json!(e);
    }
    let geometry = emit_shape(
        &model,
        Compiler::new(&model, refs),
        kind,
        &name,
        &frame,
        input.values["teeth"],
    )?;
    let result = call("sketch.solve", json!({}))?;
    if result["status"] != "solved" {
        return Err(invalid(
            "sketch",
            "Sketch solver did not accept the generated geometry",
        ));
    }
    objects.insert(name.clone(),json!({"kind":kind,"sketch":sketch,"params":input.params,"inputs":records,"geometry":geometry,"anchor":frame.origin}));
    call("storage.set", json!({"document":{"objects":objects}}))?;
    Ok(json!({"name":name,"kind":kind,"sketch":sketch,"geometry":geometry,"created":true}))
}
