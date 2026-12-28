// GASZU independently authored MQTT compatibility metadata, not wire offsets.
#pragma once
#include <cstdint>
#include <string>
namespace gaszu_wire {
struct Field { std::string key, unit, cls; uint8_t decimals; bool binary, diagnostic, unsupported; };
constexpr unsigned telemetry_count=63, field_count=66;
inline Field meta(unsigned i){
  auto sensor=[](const char*k,const char*u="",const char*c="",uint8_t d=0){return Field{k,u,c,d,false,false,false};};
  auto binary=[](const char*k){return Field{k,"","",0,true,false,false};};
  if(i>=3&&i<19)return Field{"Cell_"+std::to_string(i-2)+"_volt","V","voltage",3,false,false,false};
  if(i>=43&&i<59)return Field{"Cell_"+std::to_string(i-42)+"_ohm","Ω","",3,false,false,false};
  switch(i){
    case 0:return sensor("Tension_Totale_volt","V","voltage",2);
    case 1:return sensor("Courant_total","A","current",3);
    case 2:return sensor("SOC_pourcentage","%","battery");
    case 19:return sensor("cell_voltage_min_value","V","voltage",3);
    case 20:return sensor("cell_voltage_max_value","V","voltage",3);
    case 21:return sensor("cell_voltage_delta","V","voltage",3);
    case 22:return sensor("Puissance_Totale","W","power",3);
    case 23:return sensor("SOH_pourcentage","%");
    case 24:return sensor("Capacite_restante","Ah","",3);
    case 25:return sensor("Capacite_batterie","Ah","",3);
    case 26:return sensor("Nombre_Cycle");
    case 27:return sensor("Cycle_Capacite","Ah","",3);
    case 28:return sensor("Total_runtime","s");
    case 29:return sensor("Mos_temp","°C","temperature",1);
    case 30:return sensor("Sonde_1_temp","°C","temperature",1);
    case 31:return sensor("Sonde_2_temp","°C","temperature",1);
    case 32:return sensor("Sonde_3_temp","°C","temperature",1);
    case 33:return sensor("Sonde_4_temp","°C","temperature",1);
    case 34:return sensor("Balance_courant","A","current",3);
    case 35:return binary("Balance_Action");
    case 36:return binary("Switch_Charge");
    case 37:return binary("Switch_Decharge");
    case 38:return binary("Switch_Balance");
    case 39:return binary("Heating");
    case 40:return sensor("Heating_Current","A","current",3);
    case 41:return Field{"charge_status_time","s","",0,false,false,true};
    case 42:return Field{"charge_status","","",0,false,false,true};
    case 59:return sensor("cell_count_used");
    case 60:return sensor("cell_voltage_average","V","voltage",3);
    case 61:return sensor("cell_voltage_min_number");
    case 62:return sensor("cell_voltage_max_number");
    case 63:return Field{"reason","","",0,false,true,false};
    case 64:return Field{"last_data_at","","timestamp",0,false,true,false};
    case 65:return Field{"last_data_age","s","",0,false,true,false};
    default:return Field{"","","",0,false,false,true};
  }
}
}
