from app.calc.base import DesignAdapter, DesignInput, DesignResult
from app.calc.network.modules import DESIGNERS, run_network_units


class NetworkGravityAdapter(DesignAdapter):
    standard_id = "network_gravity"
    name_fa = "شبکه جمع‌آوری ثقلی (اسکلت)"
    name_en = "Gravity sewer network (stub)"
    maturity = "partial"

    def run(self, data: DesignInput) -> DesignResult:
        present = set(DESIGNERS.keys())
        unit_results, traces = run_network_units(data, present)
        pipe = unit_results.get("pipe") or {}
        mh = unit_results.get("manhole") or {}
        return DesignResult(
            standard_id=self.standard_id,
            status="ok",
            message="طراحی اسکلت شبکه ثقلی (مانینگ تقریبی) — هیدرولیک کامل فاز بعد",
            unit_results=unit_results,
            traces=traces,
            mass_balance={
                "network": {
                    "pipe_length_m": pipe.get("pipe_length_m"),
                    "manhole_depth_m": mh.get("depth_m"),
                    "fill_ratio": pipe.get("fill_ratio"),
                }
            },
        )
