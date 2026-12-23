
"""
Environmental simulation scenarios for the Tower Farming system.

Each scenario defines target environmental ranges for supported
sensor measurement parameters.
"""

SCENARIOS = {
    "normal": {
        "description": "Normal greenhouse operating conditions.",
        "parameters": {
            "air_temperature": {
                "min": 24.0,
                "max": 30.0,
                "max_change": 0.5,
            },
            "relative_humidity": {
                "min": 55.0,
                "max": 75.0,
                "max_change": 1.5,
            },
            "co2_concentration": {
                "min": 600.0,
                "max": 1000.0,
                "max_change": 50,
            },
        },
    },

    "high_temperature": {
        "description": "Simulates excessive greenhouse temperature.",
        "parameters": {
            "air_temperature": {
                "min": 35.0,
                "max": 42.0,
                "max_change": 0.8,
            },
            "relative_humidity": {
                "min": 40.0,
                "max": 65.0,
                "max_change": 1.5,
            },
            "co2_concentration": {
                "min": 600.0,
                "max": 1000.0,
                "max_change": 50,
            },
        },
    },

    "low_humidity": {
        "description": "Simulates unusually low greenhouse humidity.",
        "parameters": {
            "air_temperature": {
                "min": 25.0,
                "max": 32.0,
                "max_change": 0.5,
            },
            "relative_humidity": {
                "min": 25.0,
                "max": 40.0,
                "max_change": 1.5,
            },
            "co2_concentration": {
                "min": 600.0,
                "max": 1000.0,
                "max_change": 50,
            },
        },
    },

    "elevated_co2": {
        "description": "Simulates elevated CO2 concentration.",
        "parameters": {
            "air_temperature": {
                "min": 24.0,
                "max": 30.0,
                "max_change": 0.5,
            },
            "relative_humidity": {
                "min": 55.0,
                "max": 75.0,
                "max_change": 1.5,
            },
            "co2_concentration": {
                "min": 1200.0,
                "max": 1800.0,
                "max_change": 50,
            },
        },
    },
}


def get_scenario(scenario_name: str) -> dict:
    """
    Return the configuration for a scenario.

    Raises ValueError if the scenario does not exist.
    """

    scenario = SCENARIOS.get(scenario_name)

    if scenario is None:
        available = ", ".join(SCENARIOS.keys())

        raise ValueError(
            f"Unknown simulation scenario '{scenario_name}'. "
            f"Available scenarios: {available}"
        )

    return scenario


def get_available_scenarios() -> list[dict]:
    """
    Return the available simulation scenarios and descriptions.
    """

    return [
        {
            "name": name,
            "description": configuration["description"],
        }
        for name, configuration in SCENARIOS.items()
    ]
