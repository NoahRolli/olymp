"""Beantwortet "Warum läuft der Lüfter?" regelbasiert aus den Messwerten."""
import time

from config import FAN_ENTITY, FAN_OFF_C, FAN_ON_C
from models.nodes import NodeMetrics
from services import ha_service, node_service

NODE = "thoth"
MIN_CPU = 3.0   # darunter lohnt es sich nicht, einen Verursacher zu nennen
MIN_GPU = 30


def _num(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _duration(seconds: float) -> str:
    minutes = int(max(seconds, 0) // 60)
    if minutes < 1:
        return "weniger als 1 min"
    if minutes < 120:
        return f"{minutes} min"
    return f"{minutes // 60} h" if minutes < 2880 else f"{minutes // 1440} Tagen"


def _load_text(m: NodeMetrics) -> str:
    """Wer rechnet gerade? Container und Prozesse, dazu die GPU."""
    candidates = [(c.cpu_percent or 0, c.name) for c in m.containers or []]
    candidates += [(p.cpu_percent, p.name) for p in m.processes]
    top = max(candidates, default=(0, ""))
    parts = []
    if top[0] >= MIN_CPU:
        parts.append(f"Am meisten rechnet gerade {top[1]} ({_num(top[0])} % der CPU).")
    if (m.gpu_percent or 0) >= MIN_GPU:
        parts.append(f"Die GPU ist zu {m.gpu_percent} % ausgelastet.")
    return " ".join(parts) or "Gerade rechnet nichts nennenswert."


def _reason(fan_on: bool, temp: float, peak: tuple[float, float] | None) -> str:
    t, on, off = _num(temp), _num(FAN_ON_C), _num(FAN_OFF_C)
    if fan_on:
        if temp >= FAN_ON_C:
            return f"Der Lüfter läuft, weil Thoth {t} °C hat (Schwelle {on} °C)."
        if temp > FAN_OFF_C:
            text = f"Der Lüfter läuft noch nach: Thoth hat {t} °C, aus geht er erst bei {off} °C."
            if peak and peak[1] >= FAN_ON_C:
                ago = _duration(time.time() - peak[0])
                text += f" Höchstwert der letzten Stunde: {_num(peak[1])} °C vor {ago}."
            return text
        return (f"Der Lüfter läuft, obwohl Thoth nur {t} °C hat (Ausschalten bei {off} °C). "
                "Wahrscheinlich von Hand eingeschaltet, oder die Automation greift gerade nicht.")
    if temp >= FAN_ON_C:
        return (f"Der Lüfter ist aus, obwohl Thoth {t} °C hat (Schwelle {on} °C). "
                "Bitte Automation und Steckdose prüfen.")
    return f"Der Lüfter ist aus: Thoth hat {t} °C, an geht er erst bei {on} °C."


def explain_fan() -> dict:
    fan = ha_service.get_state(FAN_ENTITY)
    metrics = node_service.get_metrics(NODE)
    known = fan is not None and fan["state"] in ("on", "off")
    result = {
        "state": fan["state"] if known else None,
        "since": fan["since"] if known else None,
        "on_c": FAN_ON_C,
        "off_c": FAN_OFF_C,
        "warning": False,
    }
    temp = metrics.temperature_c if metrics else None

    if not known:
        text = ("Home Assistant ist nicht erreichbar." if fan is None
                else "Die Lüfter-Steckdose ist in Home Assistant nicht verfügbar.")
        if temp is not None:
            text += f" Thoth hat {_num(temp)} °C. {_load_text(metrics)}"
        return {**result, "warning": True, "text": text}

    fan_on = fan["state"] == "on"
    if temp is None:
        word = "läuft" if fan_on else "ist aus"
        return {**result, "warning": True,
                "text": f"Der Lüfter {word}, aber Thoth meldet gerade keine Temperatur."}

    result["warning"] = (not fan_on and temp >= FAN_ON_C) or (fan_on and temp <= FAN_OFF_C)
    reason = _reason(fan_on, temp, node_service.get_peak(NODE))
    return {**result, "text": f"{reason} {_load_text(metrics)}"}
