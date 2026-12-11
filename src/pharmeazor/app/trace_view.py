"""Turn the chain trace (built by code) into readable lines for the UI."""

from __future__ import annotations


def _verdict(ok: object) -> str:
    return "OK" if ok else "echec"


def _describe(step: dict) -> list[str]:
    kind = step.get("step", "?")
    if kind == "detect":
        drug = step.get("drug") or "aucun"
        category = step.get("category") or "aucune"
        return [f"Detection : medicament = {drug}, categorie = {category}"]
    if kind == "retrieve":
        lines = [f"Recherche : methode = {step.get('method', 'unknown')}"]
        for p in step.get("passages", []):
            page = p.get("page")
            lines.append(
                f"    document {p.get('doc_id')}, page {'?' if page is None else page}, "
                f"passage {p.get('passage_id')}"
            )
        return lines
    if kind == "llm":
        return ["Modele : reponse en cache" if step.get("cached") else "Modele : nouvel appel"]
    if kind == "gate":
        return [f"Controle {step.get('name')} : {_verdict(step.get('ok'))}"]
    if kind == "flag":
        docs = ", ".join(step.get("doc_ids", []))
        return [f"Signalement {step.get('name')} : {docs}"]
    if kind == "tool:check_numbers":
        line = f"Outil check_numbers : {_verdict(step.get('ok'))}"
        unsupported = step.get("unsupported") or []
        if unsupported:
            line += " (nombres non retrouves : " + ", ".join(map(str, unsupported)) + ")"
        return [line]
    if kind == "rules":
        applied = ", ".join(step.get("applied", [])) or "aucune"
        return [f"Regles appliquees : {applied}"]
    if kind == "final":
        return [f"Statut final : {step.get('status')}"]
    # Unknown steps (new tools) are shown as they are, never hidden.
    details = ", ".join(f"{k} = {v}" for k, v in step.items() if k != "step")
    return [f"{kind} : {details}"]


def trace_lines(trace: list[dict]) -> list[str]:
    """Numbered lines, one block per step, in the order the steps ran."""
    lines: list[str] = []
    for number, step in enumerate(trace, start=1):
        first, *rest = _describe(step)
        lines.append(f"{number}. {first}")
        lines.extend(rest)
    return lines
