# SPDX-License-Identifier: MIT
"""Bound the user-facing options for a receive-only UART reader."""
import re
import esphome.codegen as cg
import esphome.config_validation as cv
import esphome.final_validate as fv
from esphome.components import uart, time
from esphome.const import CONF_ID, CONF_UART_ID

DEPENDENCIES = ["uart", "mqtt", "time"]
ns = cg.esphome_ns.namespace("gaszu_rs485_reader")
Reader = ns.class_("Reader", cg.Component, uart.UARTDevice)

def topic_id(value):
    value = cv.string_strict(value)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", value):
        raise cv.Invalid("Use 1–48 letters, digits, hyphens or underscores")
    return value

def entity_id_prefix(value):
    value = cv.string_strict(value)
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9_]{0,30}[a-z0-9])?", value):
        raise cv.Invalid("HA entity prefix: 1–32 lowercase alphanumeric/underscore, no leading/trailing underscore")
    return value

CONFIG_SCHEMA = cv.Schema({
    cv.GenerateID(): cv.declare_id(Reader),
    cv.Required("bridge_id"): topic_id,
    cv.Optional("entity_id_prefix", default="jkbms"): entity_id_prefix,
    cv.Required("time_id"): cv.use_id(time.RealTimeClock),
    cv.Optional("charge_stage_profile", default="disabled"): cv.one_of("disabled", "jk02_32s_candidate", lower=True),
    cv.Optional("discovery_prefix", default="homeassistant"): topic_id,
    cv.Optional("freshness_ms", default=30000): cv.int_range(min=10000, max=3600000),
    cv.Optional("setup_freshness_ms", default=60000): cv.int_range(min=10000, max=3600000),
}).extend(cv.COMPONENT_SCHEMA).extend(uart.UART_DEVICE_SCHEMA)

_uart_schema = uart.final_validate_device_schema(
    "gaszu_rs485_reader", baud_rate=115200, require_rx=True, data_bits=8,
    parity="NONE", stop_bits=1,
)

def _rx_only(hub):
    if "tx_pin" in hub or "flow_control_pin" in hub:
        raise cv.Invalid("Passive sniffer forbids TX and automatic direction control")
    return hub

def _final_validate(config):
    fv.id_declaration_match_schema(_rx_only)(config[CONF_UART_ID])
    _uart_schema(config)
    return config

FINAL_VALIDATE_SCHEMA = _final_validate

async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    cg.add(var.set_bridge_id(config["bridge_id"]))
    cg.add(var.set_entity_id_prefix(config["entity_id_prefix"]))
    cg.add(var.set_discovery_prefix(config["discovery_prefix"]))
    cg.add(var.set_freshness_ms(config["freshness_ms"]))
    cg.add(var.set_setup_freshness_ms(config["setup_freshness_ms"]))
    clock = await cg.get_variable(config["time_id"])
    cg.add(var.set_time(clock))
    cg.add(var.set_stage_candidate(config["charge_stage_profile"] == "jk02_32s_candidate"))
