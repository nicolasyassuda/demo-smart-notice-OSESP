from jinja2 import Template, UndefinedError

VALID_VARS = {"nome", "data", "local", "obra", "maestro", "horario", "link_programa"}

def render_template(content: str, variables: dict) -> dict:
    try:
        tpl = Template(content)
        text = tpl.render(**variables)
        missing = [v for v in VALID_VARS if f"{{{{{v}}}}}" in content and v not in variables]
        return {"text": text, "missing_vars": missing, "error": None}
    except UndefinedError as e:
        return {"text": None, "missing_vars": [], "error": str(e)}
