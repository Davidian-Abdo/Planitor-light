"""
Enhanced Default Resources for Primavera-Level Construction Planning
Includes resources for Lots techniques, Aménagement ext, and Aménagement int
"""

from dataclasses import dataclass, field
from defaults.domain_models import WorkerResource, EquipmentResource, ProductivityUnit

# =======================
# WORKER RESOURCES
# =======================

workers = {
    "BétonArmé": WorkerResource(
        name="BétonArmé", count=200, hourly_rate=18,
        productivity_rates={
            "GO-F-03": 5, "GO-F-05": 5, "GO-S-03": 5, "GO-S-04": 5, 
            "GO-S-06": 5, "GO-S-07": 12, "FDP-07": 5, "FDP-12": 5, 
            "FDP-15": 5, "SS-04": 4, "SS-05": 4, "SS-08": 4, "GO-S-11": 4
        },
        productivity_unit=ProductivityUnit.PER_CREW_DAY,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.08,
        skills=["BétonArmé", "Coffrage", "Finition"],
        qualifications=["Certification béton armé", "Habilitation électrique"],
        max_crews={
            "GO-F-03": 25, "GO-F-05": 25, "GO-S-03": 25, "GO-S-04": 25, 
            "GO-S-06": 25, "GO-S-07": 25, "FDP-07": 25, "FDP-12": 25, 
            "FDP-15": 25, "SS-04": 20, "SS-05": 20, "SS-08": 20, "GO-S-11": 20
        },
        efficiency=1.0,
        utilization_rate=0.85,
        overtime_factor=1.5,
        night_shift_factor=0.8,
        productivity_factors={
            "basement": 0.9,
            "high_floor": 1.05,
            "hot_weather": 0.85,
            "cold_weather": 0.9
        }
    ),

    "Ferrailleur": WorkerResource(
        name="Ferrailleur", count=85, hourly_rate=18,
        productivity_rates={
            "FDP-06": 400, "FDP-11": 180, "GO-F-04": 300, 
            "GO-S-02": 180, "GO-S-05": 300
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # kg per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Ferraillage", "Soudure", "Lecture plans"],
        qualifications=["Certification ferrailleur"],
        max_crews={
            "FDP-06": 25, "FDP-11": 25, "GO-F-04": 25, 
            "GO-S-02": 25, "GO-S-05": 25
        },
        efficiency=0.95,
        utilization_rate=0.8,
        overtime_factor=1.5,
        night_shift_factor=0.7,
        productivity_factors={
            "complex_shape": 0.8,
            "standard_shape": 1.0,
            "prefabricated": 1.2
        }
    ),

    "Topographe": WorkerResource(
        name="Topographe", count=5, hourly_rate=18,
        productivity_rates={
            "PRE-01": 100, "PRE-03": 100, "TER-01": 100, 
            "FDP-01": 100, "FDP-02": 100, "FDP-05": 100, "FDP-17": 100
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # points per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.05,
        skills=["Topographie", "Géodésie", "Levé"],
        qualifications=["Diplôme topographe", "Certification GNSS"],
        max_crews={
            "PRE-01": 10, "PRE-03": 10, "TER-01": 10, 
            "FDP-01": 10, "FDP-02": 10, "FDP-05": 10, "FDP-17": 10
        },
        efficiency=1.0,
        utilization_rate=0.9,
        overtime_factor=2.0,
        night_shift_factor=0.6,
        productivity_factors={
            "good_weather": 1.1,
            "bad_weather": 0.5,
            "urban_area": 0.9,
            "open_area": 1.1
        }
    ),

    "Maçon": WorkerResource(
        name="Maçon", count=84, hourly_rate=40,
        productivity_rates={
            "PRE-02": 10, "AIN-01": 10, "SS-09": 8, "AEX-03": 12, "AEX-04": 12, "AEX-05": 10
        },
        productivity_unit=ProductivityUnit.PER_CREW_DAY,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Maçonnerie", "Enduit", "Ragréage", "Terrassement"],
        qualifications=["CAP Maçon", "Habilitation échafaudage"],
        max_crews={
            "PRE-02": 25, "AIN-01": 25, "SS-09": 20, "AEX-03": 15, "AEX-04": 15, "AEX-05": 15
        },
        efficiency=0.9,
        utilization_rate=0.85,
        overtime_factor=1.5,
        night_shift_factor=0.8,
        productivity_factors={
            "brique": 1.2,
            "parpaing": 1.0,
            "pierre": 0.7,
            "basement": 0.9,
            "exterior": 1.1
        }
    ),

    "Plaquiste": WorkerResource(
        name="Plaquiste", count=84, hourly_rate=40,
        productivity_rates={
            "AIN-02": 10, "AIN-03": 10
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Cloisonnement", "Faux-plafond", "Isolation"],
        qualifications=["Certification plaquiste"],
        max_crews={
            "AIN-02": 25, "AIN-03": 25
        },
        efficiency=1.0,
        utilization_rate=0.9,
        overtime_factor=1.5,
        night_shift_factor=0.8,
        productivity_factors={
            "standard": 1.0,
            "complex": 0.8,
            "simple": 1.2
        }
    ),

    "Étanchéiste": WorkerResource(
        name="Étanchéiste", count=83, hourly_rate=40,
        productivity_rates={
            "AIN-06": 10, "AIN-07": 10, "TOIT-02": 8, 
            "SS-06": 8, "SS-07": 12
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Étanchéité", "Pose membranes", "Soudure"],
        qualifications=["Certification étanchéiste", "Habilitation toiture"],
        max_crews={
            "AIN-06": 25, "AIN-07": 25, "TOIT-02": 15, 
            "SS-06": 15, "SS-07": 15
        },
        efficiency=0.95,
        utilization_rate=0.8,
        overtime_factor=1.8,
        night_shift_factor=0.6,
        productivity_factors={
            "good_weather": 1.2,
            "rain": 0.3,
            "cold": 0.7,
            "hot": 0.9
        }
    ),

    "Carreleur-Marbrier": WorkerResource(
        name="Carreleur-Marbrier", count=84, hourly_rate=40,
        productivity_rates={
            "AIN-04": 15, "AIN-05": 10
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.12,
        skills=["Carrelage", "Pose marbre", "Finition"],
        qualifications=["CAP Carreleur", "Certification marbrier"],
        max_crews={
            "AIN-04": 15, "AIN-05": 15
        },
        efficiency=1.0,
        utilization_rate=0.85,
        overtime_factor=1.6,
        night_shift_factor=0.7,
        productivity_factors={
            "standard_tile": 1.0,
            "large_format": 0.7,
            "marble": 0.6,
            "mosaic": 0.5
        }
    ),

    "Peintre": WorkerResource(
        name="Peintre", count=8, hourly_rate=40,
        productivity_rates={
            "AIN-08": 10, "AIN-09": 25
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Peinture", "Préparation surfaces", "Finition"],
        qualifications=["CAP Peintre"],
        max_crews={
            "AIN-08": 15, "AIN-09": 15
        },
        efficiency=1.0,
        utilization_rate=0.9,
        overtime_factor=1.5,
        night_shift_factor=0.8,
        productivity_factors={
            "interior": 1.0,
            "exterior": 0.8,
            "high_ceiling": 0.7,
            "standard": 1.0
        }
    ),

    "Charpentier": WorkerResource(
        name="Charpentier", count=15, hourly_rate=45,
        productivity_rates={
            "GO-S-08": 8, "GO-S-09": 6, "TOIT-01": 5
        },
        productivity_unit=ProductivityUnit.PER_CREW_DAY,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Charpenterie", "StructureMétallique", "Assemblage"],
        qualifications=["Certification charpentier", "Habilitation hauteur"],
        max_crews={
            "GO-S-08": 10, "GO-S-09": 8, "TOIT-01": 6
        },
        efficiency=0.9,
        utilization_rate=0.8,
        overtime_factor=2.0,
        night_shift_factor=0.5,
        productivity_factors={
            "ground_level": 1.0,
            "roof": 0.7,
            "high_work": 0.6,
            "prefabricated": 1.3
        }
    ),

    "Soudeur": WorkerResource(
        name="Soudeur", count=8, hourly_rate=50,
        productivity_rates={
            "GO-S-10": 6
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # mètres de soudure per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.2,
        skills=["Soudure", "Contrôle qualité", "Découpe"],
        qualifications=["Certification soudeur", "Habilitation soudage"],
        max_crews={
            "GO-S-10": 8
        },
        efficiency=0.95,
        utilization_rate=0.85,
        overtime_factor=1.8,
        night_shift_factor=0.7,
        productivity_factors={
            "flat_position": 1.0,
            "vertical": 0.8,
            "overhead": 0.7,
            "outdoor": 0.9
        }
    ),

    "Ascensoriste": WorkerResource(
        name="Ascensoriste", count=6, hourly_rate=55,
        productivity_rates={
            "AIN-10": 4, "LT-07": 3
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # ascenseurs per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.25,
        skills=["Ascenseurs", "Électricité", "Contrôles"],
        qualifications=["Certification ascensoriste", "Habilitation électrique"],
        max_crews={
            "AIN-10": 6, "LT-07": 6
        },
        efficiency=0.9,
        utilization_rate=0.75,
        overtime_factor=2.0,
        night_shift_factor=0.6,
        productivity_factors={
            "standard": 1.0,
            "high_speed": 0.8,
            "glass": 0.7,
            "hospital": 0.6
        }
    ),

    "Agent de netoyage": WorkerResource(
        name="Agent de netoyage", count=15, hourly_rate=25,
        productivity_rates={
            "AIN-11": 100, "AEX-09": 120
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.05,
        skills=["Nettoyage", "Déblaiement", "Tri déchets"],
        qualifications=["Formation nettoyage"],
        max_crews={
            "AIN-11": 10, "AEX-09": 10
        },
        efficiency=1.0,
        utilization_rate=0.95,
        overtime_factor=1.3,
        night_shift_factor=1.0,
        productivity_factors={
            "light": 1.2,
            "medium": 1.0,
            "heavy": 0.7,
            "final": 0.9
        }
    ),
    
    "ConducteurEngins": WorkerResource(
        name="ConducteurEngins", count=50, hourly_rate=35,
        productivity_rates={
            "TER-02": 15, "TER-03": 20, "FDP-03": 25, "FDP-04": 15, 
            "FDP-09": 20, "FDP-10": 25, "FDP-13": 20, "SS-01": 18, 
            "SS-02": 22, "AEX-01": 20
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["ConduiteEngins", "Manutention", "Sécurité"],
        qualifications=["CACES", "Permis poids lourd"],
        max_crews={
            "TER-02": 10, "TER-03": 15, "FDP-03": 10, "FDP-04": 8, 
            "FDP-09": 10, "FDP-10": 12, "FDP-13": 10, "SS-01": 8, 
            "SS-02": 10, "AEX-01": 10
        },
        efficiency=0.95,
        utilization_rate=0.85,
        overtime_factor=1.5,
        night_shift_factor=0.9,
        productivity_factors={
            "excavation": 1.0,
            "loading": 1.2,
            "precision": 0.8,
            "basement": 0.9,
            "exterior": 1.1
        }
    ),
    
    "OpérateurJetGrouting": WorkerResource(
        name="OpérateurJetGrouting", count=12, hourly_rate=45,
        productivity_rates={
            "FDP-14": 15, "FDP-16": 20
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["JetGrouting", "Injection", "Contrôle pression"],
        qualifications=["Certification jet grouting"],
        max_crews={
            "FDP-14": 6, "FDP-16": 8
        },
        efficiency=0.9,
        utilization_rate=0.8,
        overtime_factor=1.8,
        night_shift_factor=0.8,
        productivity_factors={
            "soft_soil": 1.2,
            "hard_soil": 0.8,
            "urban": 0.9,
            "open_area": 1.1
        }
    ),

    "Échafaudeur": WorkerResource(
        name="Échafaudeur", count=25, hourly_rate=22,
        productivity_rates={
            "FAC-01": 50, "FAC-05": 60
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=7.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Échafaudage", "Sécurité en hauteur", "Montage/Démontage"],
        qualifications=["Certification échafaudage", "Habilitation hauteur"],
        max_crews={
            "FAC-01": 5, "FAC-05": 5
        },
        efficiency=0.9,
        utilization_rate=0.8,
        overtime_factor=2.0,
        night_shift_factor=0.6,
        productivity_factors={
            "standard": 1.0,
            "complex": 0.7,
            "windy": 0.5,
            "rain": 0.3
        }
    ),

    "PoseurITE": WorkerResource(
        name="PoseurITE", count=30, hourly_rate=20,
        productivity_rates={
            "FAC-02": 50
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Isolation thermique", "Pose enduit", "Armature"],
        qualifications=["Certification ITE"],
        max_crews={
            "FAC-02": 8
        },
        efficiency=1.0,
        utilization_rate=0.85,
        overtime_factor=1.5,
        night_shift_factor=0.7,
        productivity_factors={
            "standard": 1.0,
            "complex_facade": 0.8,
            "hot_weather": 0.8,
            "cold_weather": 0.6
        }
    ),

    "Enduiseur": WorkerResource(
        name="Enduiseur", count=30, hourly_rate=19,
        productivity_rates={
            "FAC-03": 70
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.12,
        skills=["Enduit façade", "Finition", "Lissage"],
        qualifications=["Certification enduit"],
        max_crews={
            "FAC-03": 8
        },
        efficiency=1.0,
        utilization_rate=0.85,
        overtime_factor=1.5,
        night_shift_factor=0.7,
        productivity_factors={
            "smooth": 1.0,
            "textured": 0.8,
            "good_weather": 1.2,
            "bad_weather": 0.4
        }
    ),

    "Menuisier": WorkerResource(
        name="Menuisier", count=20, hourly_rate=38,
        productivity_rates={
            "FAC-04": 40, "AEX-08": 30
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # fenêtres/portes per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Menuiserie", "Pose", "Ajustage"],
        qualifications=["CAP Menuisier"],
        max_crews={
            "FAC-04": 6, "AEX-08": 6
        },
        efficiency=0.95,
        utilization_rate=0.9,
        overtime_factor=1.6,
        night_shift_factor=0.8,
        productivity_factors={
            "standard": 1.0,
            "large": 0.7,
            "atypical": 0.6,
            "prefabricated": 1.3
        }
    ),

    "Couvreur": WorkerResource(
        name="Couvreur", count=20, hourly_rate=23,
        productivity_rates={
            "TOIT-04": 80
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=7.5,
        shifts_per_day=1.0,
        productivity_variability=0.2,
        skills=["Couverture", "Travail en hauteur", "Étanchéité"],
        qualifications=["Certification couvreur", "Habilitation hauteur"],
        max_crews={
            "TOIT-04": 5
        },
        efficiency=0.85,
        utilization_rate=0.75,
        overtime_factor=2.0,
        night_shift_factor=0.0,
        productivity_factors={
            "standard_pitch": 1.0,
            "flat_roof": 1.2,
            "steep_pitch": 0.7,
            "wind": 0.5,
            "rain": 0.3
        }
    ),

    "Isolateur": WorkerResource(
        name="Isolateur", count=15, hourly_rate=21,
        productivity_rates={
            "TOIT-03": 100
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.1,
        skills=["Isolation", "Pose membranes", "Ventilation"],
        qualifications=["Certification isolation"],
        max_crews={
            "TOIT-03": 5
        },
        efficiency=1.0,
        utilization_rate=0.9,
        overtime_factor=1.5,
        night_shift_factor=0.7,
        productivity_factors={
            "easy_access": 1.0,
            "difficult_access": 0.6,
            "standard": 1.0,
            "complex": 0.8
        }
    ),

    "Électricien": WorkerResource(
        name="Électricien", count=25, hourly_rate=42,
        productivity_rates={
            "TOIT-05": 25, "LT-02": 30, "LT-08": 25, "LT-09": 30, 
            "LT-10": 35, "AEX-06": 40
        },
        productivity_unit=ProductivityUnit.PER_CREW_DAY,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Électricité", "Panneaux solaires", "Câblage", "Sécurité"],
        qualifications=["Certification électricien", "Habilitation électrique"],
        max_crews={
            "TOIT-05": 4, "LT-02": 8, "LT-08": 6, "LT-09": 6, 
            "LT-10": 6, "AEX-06": 6
        },
        efficiency=0.95,
        utilization_rate=0.85,
        overtime_factor=1.8,
        night_shift_factor=0.7,
        productivity_factors={
            "standard": 1.0,
            "complex": 0.7,
            "roof": 0.8,
            "ground": 1.1,
            "exterior": 1.2
        }
    ),

    "Plombier": WorkerResource(
        name="Plombier", count=22, hourly_rate=38,
        productivity_rates={
            "TOIT-06": 30, "LT-01": 40, "LT-03": 35, "LT-04": 30, 
            "AEX-02": 25
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # mètres linéaires per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.12,
        skills=["Plomberie", "Chauffage", "Drainage", "Étanchéité"],
        qualifications=["CAP Plombier", "Certification chauffage"],
        max_crews={
            "TOIT-06": 4, "LT-01": 6, "LT-03": 6, "LT-04": 6, 
            "AEX-02": 5
        },
        efficiency=0.9,
        utilization_rate=0.8,
        overtime_factor=1.6,
        night_shift_factor=0.7,
        productivity_factors={
            "standard": 1.0,
            "complex": 0.7,
            "roof": 0.8,
            "interior": 1.0,
            "exterior": 1.1
        }
    ),

    "Draineur": WorkerResource(
        name="Draineur", count=15, hourly_rate=21,
        productivity_rates={
            "SS-03": 50
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # mètres linéaires per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.15,
        skills=["Drainage", "Géotechnique", "Pose tuyaux"],
        qualifications=["Certification drainage"],
        max_crews={
            "SS-03": 4
        },
        efficiency=0.9,
        utilization_rate=0.8,
        overtime_factor=1.5,
        night_shift_factor=0.8,
        productivity_factors={
            "dry_conditions": 1.0,
            "wet_conditions": 0.7,
            "easy_access": 1.0,
            "confined": 0.6
        }
    ),

    "Climaticien": WorkerResource(
        name="Climaticien", count=18, hourly_rate=45,
        productivity_rates={
            "LT-05": 20, "LT-06": 25
        },
        productivity_unit=ProductivityUnit.PER_CREW_DAY,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.18,
        skills=["Climatisation", "Ventilation", "Contrôle température"],
        qualifications=["Certification frigoriste", "Habilitation fluides"],
        max_crews={
            "LT-05": 6, "LT-06": 6
        },
        efficiency=0.9,
        utilization_rate=0.85,
        overtime_factor=1.7,
        night_shift_factor=0.7,
        productivity_factors={
            "standard": 1.0,
            "complex": 0.7,
            "high_ceiling": 0.8,
            "basement": 0.9
        }
    ),

    "Jardinier": WorkerResource(
        name="Jardinier", count=12, hourly_rate=28,
        productivity_rates={
            "AEX-07": 50
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        productivity_variability=0.2,
        skills=["Plantation", "Taille", "Irrigation"],
        qualifications=["CAP Jardinier", "Certification paysagiste"],
        max_crews={
            "AEX-07": 6
        },
        efficiency=1.0,
        utilization_rate=0.9,
        overtime_factor=1.4,
        night_shift_factor=0.9,
        productivity_factors={
            "good_weather": 1.2,
            "rain": 0.4,
            "hot": 0.8,
            "easy_access": 1.0
        }
    ),
}

# =======================
# EQUIPMENT RESOURCES
# =======================

equipment = {
    "Chargeuse": EquipmentResource(
        name="Chargeuse", count=160, hourly_rate=100,
        productivity_rates={
            "TER-02": 120, "TER-03": 20, "GO-F-02": 40, "AEX-01": 50, 
            "AEX-03": 40, "AEX-04": 40, "AEX-09": 60
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="heavy",
        max_equipment={
            "TER-02": 6, "TER-03": 6, "GO-F-02": 4, "AEX-01": 4, 
            "AEX-03": 3, "AEX-04": 3, "AEX-09": 4
        },
        efficiency=0.95,
        utilization_rate=0.85,
        maintenance_factor=0.9,
        fuel_consumption=18.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Bulldozer": EquipmentResource(
        name="Bulldozer", count=16, hourly_rate=100,
        productivity_rates={
            "TER-02": 200, "TER-03": 20
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="heavy",
        max_equipment={
            "TER-02": 6, "TER-03": 6
        },
        efficiency=0.9,
        utilization_rate=0.8,
        maintenance_factor=0.85,
        fuel_consumption=25.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Pelle": EquipmentResource(
        name="Pelle", count=16, hourly_rate=100,
        productivity_rates={
            "TER-03": 15, "FDP-03": 20, "SS-01": 18, "AEX-02": 25
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="heavy",
        max_equipment={
            "TER-03": 6, "FDP-03": 6, "SS-01": 4, "AEX-02": 4
        },
        efficiency=0.95,
        utilization_rate=0.9,
        maintenance_factor=0.9,
        fuel_consumption=22.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Tractopelle": EquipmentResource(
        name="Tractopelle", count=16, hourly_rate=100,
        productivity_rates={
            "TER-02": 15, "TER-03": 200
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="heavy",
        max_equipment={
            "TER-02": 6, "TER-03": 6
        },
        efficiency=0.9,
        utilization_rate=0.85,
        maintenance_factor=0.88,
        fuel_consumption=20.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Niveleuse": EquipmentResource(
        name="Niveleuse", count=16, hourly_rate=100,
        productivity_rates={
            "GO-F-02": 15, "AEX-01": 20
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="heavy",
        max_equipment={
            "GO-F-02": 6, "AEX-01": 4
        },
        efficiency=0.95,
        utilization_rate=0.8,
        maintenance_factor=0.9,
        fuel_consumption=16.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Compacteur": EquipmentResource(
        name="Compacteur", count=16, hourly_rate=100,
        productivity_rates={
            "GO-F-02": 20, "AEX-01": 25, "AEX-03": 30, "AEX-04": 30
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Terrassement",
        category="medium",
        max_equipment={
            "GO-F-02": 6, "AEX-01": 4, "AEX-03": 3, "AEX-04": 3
        },
        efficiency=0.98,
        utilization_rate=0.9,
        maintenance_factor=0.92,
        fuel_consumption=12.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Grue à tour": EquipmentResource(
        name="Grue à tour", count=180, hourly_rate=150,
        productivity_rates={
            "GO-F-03": 10, "GO-S-03": 10, "GO-S-06": 10, 
            "AIN-01": 10, "AIN-02": 10, "GO-S-11": 10, "LT-07": 8
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Levage",
        category="heavy",
        max_equipment={
            "GO-F-03": 8, "GO-S-03": 8, "GO-S-06": 8, 
            "AIN-01": 8, "AIN-02": 8, "GO-S-11": 8, "LT-07": 4
        },
        efficiency=0.98,
        utilization_rate=0.95,
        maintenance_factor=0.85,
        fuel_consumption=0.0,  # électrique
        operator_required=True,
        operator_type="Grutier"
    ),

    "Grue mobile": EquipmentResource(
        name="Grue mobile", count=90, hourly_rate=150,
        productivity_rates={
            "FDP-06": 10, "FDP-11": 10, "GO-F-04": 10, 
            "GO-S-02": 10, "FAC-04": 8, "TOIT-01": 6, 
            "LT-05": 8, "AEX-05": 10, "AEX-08": 8
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Levage",
        category="heavy",
        max_equipment={
            "FDP-06": 8, "FDP-11": 8, "GO-F-04": 8, 
            "GO-S-02": 8, "FAC-04": 3, "TOIT-01": 2, 
            "LT-05": 4, "AEX-05": 4, "AEX-08": 3
        },
        efficiency=0.95,
        utilization_rate=0.9,
        maintenance_factor=0.85,
        fuel_consumption=20.0,
        operator_required=True,
        operator_type="Grutier"
    ),

    "Nacelle": EquipmentResource(
        name="Nacelle", count=25, hourly_rate=85,
        productivity_rates={
            "FAC-01": 120, "FAC-02": 120, "FAC-03": 120, 
            "FAC-04": 120, "FAC-05": 120, "TOIT-05": 120, 
            "AIN-09": 100, "AEX-06": 80
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="levage",
        category="specialized",
        max_equipment={
            "FAC-01": 5, "FAC-02": 5, "FAC-03": 5, 
            "FAC-04": 5, "FAC-05": 5, "TOIT-05": 3, 
            "AIN-09": 5, "AEX-06": 4
        },
        efficiency=0.95,
        utilization_rate=0.85,
        maintenance_factor=0.9,
        fuel_consumption=8.5,
        operator_required=True,
        operator_type="ConducteurNacelle"
    ),

    "Pump": EquipmentResource(
        name="Pump", count=35, hourly_rate=190,
        productivity_rates={
            "FDP-07": 14, "FDP-12": 16, "GO-F-05": 14, 
            "GO-S-04": 16, "GO-S-07": 16, "SS-04": 12, 
            "SS-05": 12, "SS-08": 12, "AEX-03": 15, "AEX-04": 15
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="bétonnage",
        category="medium",
        max_equipment={
            "FDP-07": 3, "FDP-12": 3, "GO-F-05": 3, 
            "GO-S-04": 3, "GO-S-07": 3, "SS-04": 3, 
            "SS-05": 3, "SS-08": 3, "AEX-03": 2, "AEX-04": 2
        },
        efficiency=0.95,
        utilization_rate=0.9,
        maintenance_factor=0.9,
        fuel_consumption=25.0,
        operator_required=True,
        operator_type="OpérateurPump"
    ),

    "Camion": EquipmentResource(
        name="Camion", count=9, hourly_rate=190,
        productivity_rates={
            "TER-03": 120, "FDP-03": 120, "SS-01": 100, "AEX-01": 80
        },
        productivity_unit=ProductivityUnit.PER_TRIP,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Transport",
        category="medium",
        max_equipment={
            "TER-03": 3, "FDP-03": 3, "SS-01": 3, "AEX-01": 3
        },
        efficiency=0.9,
        utilization_rate=0.8,
        maintenance_factor=0.85,
        fuel_consumption=30.0,
        operator_required=True,
        operator_type="Chauffeur"
    ),

    "Bétonier": EquipmentResource(
        name="Bétonier", count=9, hourly_rate=190,
        productivity_rates={
            "FDP-07": 14, "FDP-12": 16, "GO-F-05": 14, 
            "GO-S-04": 16, "GO-S-07": 16, "SS-04": 12, 
            "SS-05": 12, "SS-08": 12, "AEX-03": 10, "AEX-04": 10
        },
        productivity_unit=ProductivityUnit.PER_TRIP,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Bétonnage",
        category="medium",
        max_equipment={
            "FDP-07": 3, "FDP-12": 3, "GO-F-05": 3, 
            "GO-S-04": 3, "GO-S-07": 3, "SS-04": 3, 
            "SS-05": 3, "SS-08": 3, "AEX-03": 2, "AEX-04": 2
        },
        efficiency=0.9,
        utilization_rate=0.85,
        maintenance_factor=0.88,
        fuel_consumption=28.0,
        operator_required=True,
        operator_type="Chauffeur"
    ),

    "Manito": EquipmentResource(
        name="Manito", count=19, hourly_rate=190,
        productivity_rates={
            "AIN-01": 14, "AIN-02": 16, "AIN-03": 16, 
            "LT-01": 12, "LT-02": 12, "LT-03": 12
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="Transport",
        category="light",
        max_equipment={
            "AIN-01": 8, "AIN-02": 8, "AIN-03": 8, 
            "LT-01": 6, "LT-02": 6, "LT-03": 6
        },
        efficiency=0.98,
        utilization_rate=0.95,
        maintenance_factor=0.92,
        fuel_consumption=10.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),
    
    "Foreuse": EquipmentResource(
        name="Foreuse", count=8, hourly_rate=200,
        productivity_rates={
            "FDP-03": 15, "FDP-13": 20, "FDP-15": 18
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=10.0,
        shifts_per_day=1.2,
        type="Fondations",
        category="heavy",
        max_equipment={
            "FDP-03": 4, "FDP-13": 4, "FDP-15": 4
        },
        efficiency=0.9,
        utilization_rate=0.8,
        maintenance_factor=0.8,
        fuel_consumption=35.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),
    
    "Hydrofraise": EquipmentResource(
        name="Hydrofraise", count=4, hourly_rate=320,
        productivity_rates={
            "FDP-09": 12, "FDP-10": 15, "SS-02": 10
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=10.0,
        shifts_per_day=1.5,
        type="Fondations",
        category="heavy",
        max_equipment={
            "FDP-09": 2, "FDP-10": 2, "SS-02": 2
        },
        efficiency=0.9,
        utilization_rate=0.8,
        maintenance_factor=0.85,
        fuel_consumption=45.0,
        operator_required=True,
        operator_type="ConducteurHydrofraise"
    ),

    "Échafaudage": EquipmentResource(
        name="Échafaudage", count=50, hourly_rate=45,
        productivity_rates={
            "FAC-01": 100, "FAC-05": 120
        },
        productivity_unit=ProductivityUnit.PER_UNIT,  # m² per day
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="échafaudage",
        category="specialized",
        max_equipment={
            "FAC-01": 10, "FAC-05": 10
        },
        efficiency=1.0,
        utilization_rate=0.9,
        maintenance_factor=0.95,
        operator_required=True,
        operator_type="Échafaudeur"
    ),

    "Monte-charge": EquipmentResource(
        name="Monte-charge", count=12, hourly_rate=65,
        productivity_rates={
            "AIN-04": 50, "AIN-05": 40, "LT-01": 60, "LT-02": 60, 
            "LT-03": 60, "LT-04": 60, "LT-08": 40, "LT-09": 40, "LT-10": 40
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="levage",
        category="light",
        max_equipment={
            "AIN-04": 2, "AIN-05": 2, "LT-01": 2, "LT-02": 2, 
            "LT-03": 2, "LT-04": 2, "LT-08": 2, "LT-09": 2, "LT-10": 2
        },
        efficiency=0.98,
        utilization_rate=0.9,
        maintenance_factor=0.92,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),

    "Compresseur": EquipmentResource(
        name="Compresseur", count=15, hourly_rate=45,
        productivity_rates={
            "FAC-03": 60, "AIN-08": 70, "AIN-09": 60, "AEX-03": 50
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="air",
        category="light",
        max_equipment={
            "FAC-03": 4, "AIN-08": 4, "AIN-09": 4, "AEX-03": 3
        },
        efficiency=0.95,
        utilization_rate=0.85,
        maintenance_factor=0.9,
        fuel_consumption=15.0,
        operator_required=True,
        operator_type="Ouvrier"
    ),

    "Groupe électrogène": EquipmentResource(
        name="Groupe électrogène", count=8, hourly_rate=75,
        productivity_rates={
            "FDP-07": 100, "FDP-12": 100, "SS-04": 100, "AEX-02": 80
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=24.0,
        shifts_per_day=3.0,
        type="énergie",
        category="medium",
        max_equipment={
            "FDP-07": 2, "FDP-12": 2, "SS-04": 2, "AEX-02": 2
        },
        efficiency=0.98,
        utilization_rate=0.95,
        maintenance_factor=0.85,
        fuel_consumption=40.0,
        operator_required=True,
        operator_type="Électricien"
    ),

    "Pompe à eau": EquipmentResource(
        name="Pompe à eau", count=10, hourly_rate=55,
        productivity_rates={
            "SS-03": 80, "TOIT-06": 60, "AEX-02": 70, "AEX-07": 50
        },
        productivity_unit=ProductivityUnit.PER_HOUR,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="drainage",
        category="light",
        max_equipment={
            "SS-03": 3, "TOIT-06": 2, "AEX-02": 3, "AEX-07": 3
        },
        efficiency=0.9,
        utilization_rate=0.8,
        maintenance_factor=0.88,
        fuel_consumption=12.0,
        operator_required=True,
        operator_type="Plombier"
    ),

    "Petit engin": EquipmentResource(
        name="Petit engin", count=20, hourly_rate=65,
        productivity_rates={
            "AEX-01": 40, "AEX-06": 30, "AEX-07": 35, "AEX-09": 50
        },
        productivity_unit=ProductivityUnit.PER_SHIFT,
        hours_per_day=8.0,
        shifts_per_day=1.0,
        type="divers",
        category="light",
        max_equipment={
            "AEX-01": 6, "AEX-06": 4, "AEX-07": 6, "AEX-09": 6
        },
        efficiency=0.95,
        utilization_rate=0.9,
        maintenance_factor=0.9,
        fuel_consumption=8.0,
        operator_required=True,
        operator_type="ConducteurEngins"
    ),
}