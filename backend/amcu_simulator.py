"""
AMCU Simulation Engine (Automated Milk Collection Unit)
Simulates digital weighing scale, ultrasonic milk analyzer, and automatic rate computation.
Implements Richmond's dairy formula for SNF calculation:
    SNF% = (CLR / 4) + (0.2 * FAT) + 0.36
"""
import random

class AMCUSimulator:
    PRESETS = {
        'cow_standard': {
            'name': 'Standard Cow Milk',
            'milk_type': 'Cow',
            'fat_range': (3.8, 4.3),
            'clr_range': (28.0, 29.5),
            'temp_range': (24.0, 28.0)
        },
        'cow_premium': {
            'name': 'High Quality Cow Milk (Jersey/HF)',
            'milk_type': 'Cow',
            'fat_range': (4.3, 5.0),
            'clr_range': (29.0, 31.0),
            'temp_range': (24.0, 28.0)
        },
        'cow_lean': {
            'name': 'Low Fat Cow Milk',
            'milk_type': 'Cow',
            'fat_range': (3.2, 3.6),
            'clr_range': (26.5, 28.0),
            'temp_range': (24.0, 28.0)
        },
        'buffalo_standard': {
            'name': 'Standard Buffalo Milk (Murrah)',
            'milk_type': 'Buffalo',
            'fat_range': (6.3, 7.2),
            'clr_range': (29.5, 31.5),
            'temp_range': (24.0, 28.0)
        },
        'buffalo_premium': {
            'name': 'High Fat Buffalo Milk',
            'milk_type': 'Buffalo',
            'fat_range': (7.5, 9.2),
            'clr_range': (30.5, 32.5),
            'temp_range': (24.0, 28.0)
        }
    }

    @staticmethod
    def calculate_snf(clr: float, fat: float) -> float:
        """
        Richmond's Dairy Formula:
        SNF% = (CLR / 4) + (0.2 * FAT) + 0.36
        """
        snf = (clr / 4.0) + (0.2 * fat) + 0.36
        return round(snf, 2)

    @staticmethod
    def calculate_clr(fat: float, snf: float) -> float:
        """
        Derive CLR from FAT and SNF
        """
        clr = (snf - 0.36 - (0.2 * fat)) * 4.0
        return max(24.0, round(clr, 1))

    @staticmethod
    def calculate_rate(milk_type: str, fat: float, snf: float, rate_chart) -> float:
        """
        Two-axis Fat & SNF calculation:
        Rate = Base_Rate + (Fat - Base_Fat) * Fat_Factor + (SNF - Base_SNF) * SNF_Factor
        """
        if not rate_chart:
            # Fallback default formulas
            if milk_type.lower() == 'buffalo':
                base_rate, base_fat, base_snf, f_fac, s_fac = 46.0, 6.5, 9.0, 4.5, 3.0
            else:
                base_rate, base_fat, base_snf, f_fac, s_fac = 36.0, 4.0, 8.5, 4.0, 2.5
            min_r, max_r = 24.0, 75.0
        else:
            base_rate = rate_chart.base_rate
            base_fat = rate_chart.base_fat
            base_snf = rate_chart.base_snf
            f_fac = rate_chart.fat_factor
            s_fac = rate_chart.snf_factor
            min_r = rate_chart.min_rate
            max_r = rate_chart.max_rate

        calculated_rate = base_rate + ((fat - base_fat) * f_fac) + ((snf - base_snf) * s_fac)
        clamped_rate = max(min_r, min(max_r, calculated_rate))
        return round(clamped_rate, 2)

    @classmethod
    def simulate_sample(cls, preset_key='cow_standard', min_qty=5.0, max_qty=25.0):
        """
        Generate realistic electronic analyzer readings
        """
        preset = cls.PRESETS.get(preset_key, cls.PRESETS['cow_standard'])
        fat = round(random.uniform(*preset['fat_range']), 2)
        clr = round(random.uniform(*preset['clr_range']), 1)
        temp = round(random.uniform(*preset['temp_range']), 1)
        snf = cls.calculate_snf(clr, fat)
        quantity = round(random.uniform(min_qty, max_qty), 1)

        return {
            'milk_type': preset['milk_type'],
            'quantity': quantity,
            'fat': fat,
            'clr': clr,
            'snf': snf,
            'temperature_c': temp,
            'device_status': 'CALIBRATED_ONLINE',
            'analyzer_model': 'MilkScan Ultrasonic v4.2',
            'scale_model': 'DigiScale Precision AMCU-200'
        }
