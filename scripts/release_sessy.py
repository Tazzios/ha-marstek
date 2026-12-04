#!/usr/bin/env python3
"""Genereer de Sessy X-range blueprint uit de Marstek X-range blueprint.

Gebruik (vanuit de ha-marstek map):
    python scripts/release_sessy.py
    python scripts/release_sessy.py --out "../ha-sessy-examples/blueprints/automation/sessy/sessy- x-range om.yaml"
    python scripts/release_sessy.py --check   # alleen controleren, niets schrijven

Elke vervanging moet precies 1x matchen. Verandert de Marstek-blueprint
op een plek die het script aanpast, dan stopt het script met een foutmelding
en moet de betreffende regel hieronder worden bijgewerkt.
"""
import argparse
import difflib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARSTEK = ROOT / "blueprints" / "marstek x range om blueprint.yaml"
SESSY_DEFAULT = ROOT.parent / "ha-sessy-examples" / "blueprints" / "automation" / "sessy" / "sessy- x-range om.yaml"
SESSY_SOURCE_URL = "https://github.com/PimDoos/ha-sessy-examples/blob/main/blueprints/automation/sessy/sessy-%20x-range%20om.yaml"

SESSY_MAX_POWER = 2200
SESSY_BALANCING_DEFAULT = 1600

# --------------------------------------------------------------------------
# Sessy-specifieke blokken
# --------------------------------------------------------------------------
SESSY_FILTER = """\
            device:
              filter:
                integration: sessy
                model: "Sessy Battery"
              multiple: true
"""

SESSY_ESV = """\
  #Entity Search Values for the Sessy integration.
  esv_ac_power: "_power_setpoint$"
  esv_soc: "(?<!minimum_)state_of_charge$"
  esv_strategy: "_power_strategy$"
  esv_setpoint: "_power_setpoint$"
  esv_state: "_system_state$"

"""

SESSY_ENTITIES = """\
      battery_strategy_entity: >
        {% set entities = namespace(strategy=[]) %}
        {% for device_id in device_ids %}
          {% set entities.strategy = entities.strategy + [device_entities(device_id) | list | select("search", esv_strategy) | list | join("")] %}
        {% endfor %}
        {{ entities.strategy[priority_offset:] + entities.strategy[:priority_offset] }}

      battery_setpoint_entity: >
        {% set entities = namespace(setpoint=[]) %}
        {% for device_id in device_ids %}
          {% set entities.setpoint = entities.setpoint + [device_entities(device_id) | list | select("search", esv_setpoint) | list | join("")] %}
        {% endfor %}
        {{ entities.setpoint[priority_offset:] + entities.setpoint[:priority_offset] }}

      battery_soc_entity: >
        {% set entities = namespace(soc=[]) %}
        {% for device_id in device_ids %}
          {% set entities.soc = entities.soc + [device_entities(device_id) | list | select("search", esv_soc) | list | join("")] %}
        {% endfor %}
        {{ entities.soc[priority_offset:] + entities.soc[:priority_offset] }}

      battery_state_entity: >
        {% set entities = namespace(state=[]) %}
        {% for device_id in device_ids %}
          {% set entities.state = entities.state + [device_entities(device_id) | list | select("search", esv_state) | list | join("")] %}
        {% endfor %}
        {{ entities.state[priority_offset:] + entities.state[:priority_offset] }}

"""

SESSY_DEBUG3 = """\
                Debug3 entities
                battery_strategy_entity: {{ battery_strategy_entity }}
                battery_setpoint_entity: {{ battery_setpoint_entity }}
                battery_soc_entity: {{ battery_soc_entity }}
                battery_state_entity: {{ battery_state_entity }}
"""

SESSY_ACTIONS = """\
  - variables:
      battery_setpoints: >
        {% set num_optimal = ((setpoint | abs) / balancing_battery_power) | round(0,'ceil') %}
        {% set batteries = namespace(entities=[], available=[], standby=[]) %}

        {# Verdeel batteries in beschikbaar / standby #}
        {% for i in range(0,battery_count) %}
          {% if batteries.available | count < num_optimal
            and states(battery_strategy_entity[i]) == "api"
            and states(battery_state_entity[i]) != "error"
            and (states(battery_soc_entity[i]) | int >= min_battery_level or setpoint < 0)
            and (states(battery_state_entity[i]) != "battery_empty" or setpoint < 0)
            and (states(battery_soc_entity[i]) | int <= max_battery_level or setpoint > 0)
            and (states(battery_state_entity[i]) != "battery_full" or setpoint > 0) %}
            {% set batteries.available = batteries.available + [i] %}
          {% else %}
            {% set batteries.standby = batteries.standby + [i] %}
          {% endif %}
        {% endfor %}

        {% set divisor = (batteries.available | count) if (batteries.available | count) > 0 else 1 %}
        {% for i in batteries.available %}
          {% set value = (setpoint / divisor) | int %}

          {# Pas max en min limieten toe #}
          {% set value = [[value, -max_battery_power] | max, max_battery_power] | min %}
          {% if value | abs < min_battery_power %}
            {% set value = 0 %}
          {% endif %}
          {% set batteries.entities = batteries.entities + [{
            "setpoint": battery_setpoint_entity[i],
            "strategy": battery_strategy_entity[i],
            "value": value
          }] %}
        {% endfor %}

        {% for i in batteries.standby %}
          {% set batteries.entities = batteries.entities + [{
            "setpoint": battery_setpoint_entity[i],
            "strategy": battery_strategy_entity[i],
            "value": 0
          }] %}
        {% endfor %}

        {{ batteries.entities }}

  - choose:
      - conditions:
          - condition: template
            value_template: "{{ debug }}"
        sequence:
          - service: logbook.log
            data:
              name: "Debug"
              message: >
                Debug4 setpoints
                battery_setpoints: {{ battery_setpoints }}

  - repeat:
      for_each: >
        {{ battery_setpoints }}
      sequence:
        - if:
            - condition: template
              value_template: >
                {{ states(repeat.item.strategy) == "api" }}
          then:
            - action: number.set_value
              continue_on_error: true
              target:
                entity_id: >
                  {{ repeat.item.setpoint }}
              data:
                value: >
                  {{ repeat.item.value | int }}

"""


def sub_once(text, pattern, repl, label, flags=re.S):
    new, n = re.subn(pattern, lambda m: repl(m) if callable(repl) else repl, text, flags=flags)
    if n != 1:
        sys.exit(f"FOUT: '{label}' matchte {n}x i.p.v. 1x. Pas release_sessy.py aan op de nieuwe Marstek-blueprint.")
    return new


def convert(src):
    t = src

    # Header: mode toevoegen, naam, url en eerste beschrijvingsregel
    t = "mode: single\nmax_exceeded: silent\n\n" + t
    t = sub_once(t, r"  name: Marstek X range on the Meter\n", "  name: Sessy X range on the Meter\n", "naam")
    t = sub_once(t, r"  source_url: [^\n]*\n", f"  source_url: {SESSY_SOURCE_URL}\n", "source_url")
    t = sub_once(t, r"    Control Marstek Batteries with modbus ",
                 "    Control Sessy Batteries (generated from the Marstek blueprint) ", "beschrijving")

    # Device filter
    t = sub_once(t, r"            device:\n              filter:\n(?:                - integration: [^\n]+\n)+              multiple: true\n",
                 SESSY_FILTER, "device filter")

    # RS485-input en -variabele weg
    t = sub_once(t, r"        force_rs485_enable:\n.*?            boolean:\n", "", "force_rs485 input")
    t = sub_once(t, r"  force_rs485_enable: !input force_rs485_enable\n", "", "force_rs485 variabele")

    # Vermogens in de power-sectie
    def power(m):
        s = m.group(0).replace("max: 2500", f"max: {SESSY_MAX_POWER}")
        s = s.replace("default: 2500", f"default: {SESSY_MAX_POWER}")
        return re.sub(r"(battery_optimal_balancing:.*?default: )2000", rf"\g<1>{SESSY_BALANCING_DEFAULT}", s, flags=re.S)
    t = sub_once(t, r"        battery_optimal_min:.*?        battery_optimal_max:.*?unit_of_measurement: \"Watt\"\n", power, "power sectie")

    # Entity search values
    t = sub_once(t, r"  #Entity Search Values.*?(?=\ntriggers?:)", SESSY_ESV, "entity search values")

    # Entities ophalen
    t = sub_once(t, r"      battery_rs485_control_entity: >\n.*?(?=  - choose:)", SESSY_ENTITIES, "entity variabelen")
    t = sub_once(t, r"                Debug3 entities\n(?:                battery_[^\n]+\n)+", SESSY_DEBUG3, "debug3")

    # RS485 forceren weg
    t = sub_once(t, r"  # --- Force RS485 enable.*?(?=  - variables:\n      battery_setpoints:)", "", "force rs485 actie")

    # Verdeling + aansturing
    t = sub_once(t, r"  - variables:\n      battery_setpoints: >\n.*?(?=  - delay: !input update_interval)", SESSY_ACTIONS, "acties")

    # Controle op achtergebleven Marstek-specifieke termen
    left = [w for w in ("rs485", "setpointcharge", "setpointdischarge", "marstek_modbus", "esphome", "battery_mode_entity")
            if w in t.lower()]
    if left:
        sys.exit(f"FOUT: nog Marstek-termen over: {left}")
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marstek", type=Path, default=MARSTEK)
    ap.add_argument("--out", type=Path, default=SESSY_DEFAULT)
    ap.add_argument("--check", action="store_true", help="niets schrijven, alleen diff tonen")
    a = ap.parse_args()

    src = a.marstek.read_text(encoding="utf-8")
    out = convert(src)

    old = a.out.read_text(encoding="utf-8") if a.out.exists() else ""
    diff = list(difflib.unified_diff(old.splitlines(), out.splitlines(), str(a.out), "gegenereerd", lineterm=""))
    print(f"{len(diff)} diff-regels t.o.v. {a.out}")
    if a.check:
        print("\n".join(diff))
        return
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(out, encoding="utf-8", newline="\n")
    print(f"Geschreven: {a.out}")


if __name__ == "__main__":
    main()
