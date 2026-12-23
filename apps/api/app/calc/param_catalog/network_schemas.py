from app.calc.param_catalog.types import OutputField, ParamField, UnitSchema

STD = "network_gravity"


def _p(**kwargs) -> ParamField:
    return ParamField(**kwargs)


def _o(**kwargs) -> OutputField:
    return OutputField(**kwargs)


NETWORK_UNIT_SCHEMAS: dict[str, UnitSchema] = {
    "manhole": UnitSchema(
        standard_id=STD,
        unit_type="manhole",
        label_fa="منهول",
        label_en="Manhole",
        maturity="partial",
        inputs=[
            _p(key="diameter_m", label_fa="قطر داخلی", label_en="Diameter", unit="m", default=1.2, min=0.8, max=2.5, group="geometry"),
            _p(key="ground_elev_m", label_fa="تراز زمین", label_en="Ground elev", unit="m", default=100.0, group="geometry"),
            _p(key="invert_elev_m", label_fa="تراز کف", label_en="Invert", unit="m", default=97.5, group="geometry"),
            _p(key="lateral_inflow_lps", label_fa="دبی ورودی جانبی", label_en="Lateral inflow", unit="L/s", default=0.0, min=0, max=1000, group="hydraulic"),
            _p(key="cover_type", label_fa="نوع دریچه", label_en="Cover", dtype="enum", default="heavy", options=["light", "heavy"], group="equipment"),
        ],
        outputs=[
            _o(key="depth_m", label_fa="عمق", label_en="Depth", unit="m"),
            _o(key="excavation_m3", label_fa="خاکبرداری", label_en="Excavation", unit="m³", group="qto"),
            _o(key="concrete_m3", label_fa="بتن", label_en="Concrete", unit="m³", group="qto"),
            _o(key="equipment_count", label_fa="دریچه", label_en="Covers", unit="ea", group="equipment"),
        ],
    ),
    "pipe": UnitSchema(
        standard_id=STD,
        unit_type="pipe",
        label_fa="لوله ثقلی",
        label_en="Gravity pipe",
        maturity="partial",
        inputs=[
            _p(key="length_m", label_fa="طول", label_en="Length", unit="m", default=40.0, min=5, max=200, group="geometry"),
            _p(key="diameter_mm", label_fa="قطر اسمی", label_en="DN", unit="mm", default=300, min=200, max=1200, group="geometry"),
            _p(key="slope", label_fa="شیب", label_en="Slope", unit="m/m", default=0.004, min=0.001, max=0.05, group="hydraulic"),
            _p(key="n_manning", label_fa="ضریب مانینگ", label_en="Manning n", unit="-", default=0.013, min=0.01, max=0.02, group="hydraulic"),
            _p(key="material", label_fa="جنس", label_en="Material", dtype="enum", default="PVC", options=["PVC", "PE", "Concrete", "GRP"], group="equipment"),
            _p(key="design_flow_lps", label_fa="دبی طراحی", label_en="Design Q", unit="L/s", default=25.0, min=1, max=500, group="hydraulic"),
        ],
        outputs=[
            _o(key="velocity_mps", label_fa="سرعت تقریبی", label_en="Velocity", unit="m/s", group="hydraulic"),
            _o(key="full_flow_lps", label_fa="ظرفیت پر", label_en="Full capacity", unit="L/s", group="hydraulic"),
            _o(key="fill_ratio", label_fa="نسبت پرشدگی", label_en="Fill ratio", unit="-", group="hydraulic"),
            _o(key="trench_excavation_m3", label_fa="خاکبرداری ترانشه", label_en="Trench excav.", unit="m³", group="qto"),
            _o(key="pipe_length_m", label_fa="طول لوله", label_en="Pipe length", unit="m", group="qto"),
            _o(key="equipment_count", label_fa="قطعات اتصال", label_en="Fittings", unit="ea", group="equipment"),
        ],
    ),
    "outfall": UnitSchema(
        standard_id=STD,
        unit_type="outfall",
        label_fa="نقطه تحویل",
        label_en="Outfall",
        maturity="partial",
        inputs=[
            _p(key="invert_elev_m", label_fa="تراز کف تحویل", label_en="Invert", unit="m", default=96.0, group="geometry"),
            _p(key="max_flow_lps", label_fa="دبی حداکثر", label_en="Max Q", unit="L/s", default=80.0, group="hydraulic"),
        ],
        outputs=[
            _o(key="structure_count", label_fa="سازه تحویل", label_en="Structures", unit="ea", group="equipment"),
            _o(key="concrete_m3", label_fa="بتن", label_en="Concrete", unit="m³", group="qto"),
        ],
    ),
    "lift_station": UnitSchema(
        standard_id=STD,
        unit_type="lift_station",
        label_fa="ایستگاه پمپاژ شبکه",
        label_en="Lift station",
        maturity="partial",
        inputs=[
            _p(key="duty_flow_lps", label_fa="دبی کار", label_en="Duty flow", unit="L/s", default=40.0, group="hydraulic"),
            _p(key="head_m", label_fa="هد", label_en="Head", unit="m", default=15.0, group="hydraulic"),
            _p(key="n_duty", label_fa="پمپ در مدار", label_en="Duty", dtype="integer", default=2, group="equipment"),
            _p(key="n_standby", label_fa="آماده", label_en="Standby", dtype="integer", default=1, group="equipment"),
        ],
        outputs=[
            _o(key="wet_well_m3", label_fa="حجم چاه تر", label_en="Wet well", unit="m³"),
            _o(key="power_kw", label_fa="توان تقریبی", label_en="Power", unit="kW", group="equipment"),
            _o(key="equipment_count", label_fa="تعداد پمپ", label_en="Pumps", unit="ea", group="equipment"),
            _o(key="concrete_m3", label_fa="بتن", label_en="Concrete", unit="m³", group="qto"),
            _o(key="excavation_m3", label_fa="خاکبرداری", label_en="Excavation", unit="m³", group="qto"),
        ],
    ),
}
