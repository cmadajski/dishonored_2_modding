//! Read-only JSONL adapter. Unlike `void-tool list`, retain IDs, payload hashes
//! and split image metadata. Never create files from resource names.
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::io::{self, Write};
use std::path::Path;
use void_formats::bim::Image;
use void_formats::material::{Material, image_resource_name};
use void_res::{Entry, Installation, Lookup, MapResources};

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn hash(data: &[u8]) -> String {
    use std::fmt::Write;
    let mut result = String::with_capacity(64);
    for byte in Sha256::digest(data) {
        write!(result, "{byte:02x}").unwrap();
    }
    result
}

fn material(text: &str) -> Result<Value> {
    let mat = Material::parse(text)?;
    let slots: Vec<_> = mat
        .image_slots()
        .map(|(key, src)| {
            // An image program is not a direct file binding.
            (key, image_resource_name(src))
        })
        .collect();
    Ok(json!({
        "program": mat.program(), "slots": slots,
        "parallax_option": mat.option("useParallaxMapping"),
        "parallax_top_level": mat.text("useParallaxMapping"),
    }))
}

fn image(
    inst: &Installation,
    group: usize,
    lookup: &Lookup,
    e: &Entry,
    data: &[u8],
) -> Result<Value> {
    if e.name.ends_with(".bimage7") {
        let img = Image::parse(data)?;
        let h = &img.header;
        let mips: Vec<_> = img
            .mips
            .iter()
            .map(|m| (m.level, m.face, m.width, m.height, hash(&m.data)))
            .collect();
        return Ok(json!({
            "format": img.format.map(|f| format!("{f:?}")),
            "fields": [h.format_field, h.numeric_field], "type": h.texture_type,
            "width": h.width, "height": h.height, "depth": h.depth, "faces": h.faces,
            "stored": [h.stored_width, h.stored_height], "flags": h.flags(),
            "levels": h.total_mips, "streamed": img.streamed_mips(), "mips": mips,
        }));
    }
    let (name, n) = e.name.rsplit_once("_mip").ok_or("not a named BIM or mip")?;
    let level = n.parse::<u32>()?;
    let bases = lookup.by_kind_name("image", name);
    let [base] = bases.as_slice() else {
        return Err("missing or ambiguous base".into());
    };
    if base.id != e.id {
        return Err("base has a different logical ID".into());
    }
    let img = Image::parse(&inst.read(group, base)?)?;
    if level >= img.streamed_mips() {
        return Err("unexpected part number".into());
    }
    let mip = img.parse_streamed(level, data)?;
    Ok(json!({"level": level, "face": mip.face, "width": mip.width,
              "height": mip.height, "pixels_sha256": hash(&mip.data)}))
}

fn details(
    inst: &Installation,
    group: usize,
    lookup: &Lookup,
    e: &Entry,
    data: &[u8],
) -> Result<Value> {
    match e.kind.as_str() {
        "image" => image(inst, group, lookup, e, data),
        "material" => material(std::str::from_utf8(data)?),
        _ if e.name.ends_with(".mapresources") => {
            let map = MapResources::parse(data)?;
            let ids: Vec<_> = map.records.iter().map(|r| r.id).collect();
            Ok(json!({"ids": ids}))
        }
        _ => Ok(Value::Null),
    }
}

fn main() -> Result<()> {
    let root = std::env::args_os().nth(1).ok_or("expected game root")?;
    let inst = Installation::open(Path::new(&root))?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (group, catalog) in inst.groups.iter().enumerate() {
        let entries = &catalog.index.entries;
        let lookup = Lookup::new(&catalog.index);
        writeln!(
            out,
            "{}",
            json!({
                "catalog": inst.master.groups[group].index_file,
                "sha256": hash(&std::fs::read(&catalog.index_path)?), "entries": entries.len(),
            })
        )?;
        for e in entries {
            // Missing files, invalid offsets and decompression errors are fatal.
            // Keep semantic parse failures visible, without dropping the entry.
            let data = inst.read(group, e)?;
            let mut row = json!({
                "kind": e.kind, "id": e.id, "name": e.name, "source": e.source,
                "flags": e.flags, "location": e.location.0, "offset": e.offset,
                "size": e.size, "packed": e.packed_size, "sha256": hash(&data),
            });
            if e.kind == "material" {
                let lower = String::from_utf8_lossy(&data).to_ascii_lowercase();
                row["parallax_token"] = json!(lower.contains("useparallaxmapping"));
                row["height_token"] = json!(lower.contains("heightmap"));
            }
            match details(&inst, group, &lookup, e, &data) {
                Ok(Value::Null) => (),
                Ok(value) => row["details"] = value,
                Err(error) => row["review"] = json!(error.to_string()),
            }
            writeln!(out, "{row}")?;
        }
    }
    out.flush()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn option_is_not_a_comment_or_a_binding() {
        let m = material("{\n// useParallaxMapping 1\nheightMap ipr_test(0)\n}").unwrap();
        assert!(m["parallax_option"].is_null());
        assert_eq!(m["slots"], json!([["heightMap", null]]));
        let m = material("{\noptions { useParallaxMapping 1 }\nheightmap A.tga\n}").unwrap();
        assert_eq!(m["parallax_option"], "1");
        assert_eq!(m["slots"][0][1], "generated/image/a.bimage7");
        assert!(material("{").is_err());
    }
}
