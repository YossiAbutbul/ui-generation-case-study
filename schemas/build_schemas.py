"""Builds the JSON schemas sent to the API in approaches B1 and B2.

B1: the original representation. Validation rules can be expressed only as a regex (`pattern`).
B2: B1 plus access to the library validators (`validator`) and `minLength`,
    i.e. the same validation capabilities that approach C gets from ds.js.
Run:  python schemas/build_schemas.py   (writes b1.json and b2.json)
"""
import json, os, copy

VALIDATORS = ["email", "mobileIL", "israeliId", "age18", "companyId", "licensePlateIL", "notPastDate"]

def nullable(schema):
    return {"anyOf": [schema, {"type": "null"}]}

FIELD_B1 = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "Technical name of the field (also used as id)."},
        "label": {"type": "string"},
        "type": {"type": "string", "enum": ["text", "email", "tel", "date", "textarea", "select", "checkbox"]},
        "required": {"type": "boolean"},
        "pattern": nullable({"type": "string", "description":
            "JavaScript regular expression the whole value must match (anchors are added automatically). "
            "Dates are matched in YYYY-MM-DD form. null if no pattern."}),
        "options": {"type": "array", "description": "For select fields only; empty array otherwise.",
                    "items": {"type": "object",
                              "properties": {"value": {"type": "string"}, "label": {"type": "string"}},
                              "required": ["value", "label"], "additionalProperties": False}},
        "showWhen": nullable({"type": "object", "description": "Show (and validate) the field only when another field equals a value.",
                              "properties": {"field": {"type": "string"}, "equals": {"type": "string"}},
                              "required": ["field", "equals"], "additionalProperties": False}),
        "errorMessage": nullable({"type": "string"}),
    },
    "additionalProperties": False,
}
FIELD_B1["required"] = list(FIELD_B1["properties"].keys())

FIELD_B2 = copy.deepcopy(FIELD_B1)
FIELD_B2["properties"]["validator"] = nullable({"type": "string", "enum": VALIDATORS, "description":
    "Built-in library validator: email, mobileIL (Israeli mobile), israeliId (9 digits + check digit), "
    "age18 (birth date of a person aged 18+ today), companyId (9 digits), licensePlateIL (7-8 digits), "
    "notPastDate (date not before today). null if none."})
FIELD_B2["properties"]["minLength"] = nullable({"type": "integer", "description": "Minimum number of characters, or null."})
FIELD_B2["required"] = list(FIELD_B2["properties"].keys())

def ui_schema(field):
    step = {"type": "object",
            "properties": {"title": {"type": "string"},
                           "isSummary": {"type": "boolean", "description": "true for a final step that shows a summary of all earlier values."},
                           "fields": {"type": "array", "items": field}},
            "required": ["title", "isSummary", "fields"], "additionalProperties": False}
    return {"type": "object",
            "properties": {"title": {"type": "string"},
                           "steps": {"type": "array", "description": "One step for a single-page form; several steps for a wizard.", "items": step},
                           "submitLabel": {"type": "string"}},
            "required": ["title", "steps", "submitLabel"], "additionalProperties": False}

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for name, field in (("b1", FIELD_B1), ("b2", FIELD_B2)):
        with open(os.path.join(here, f"{name}.json"), "w", encoding="utf-8") as fh:
            json.dump(ui_schema(field), fh, ensure_ascii=False, indent=2)
    print("wrote b1.json, b2.json")
