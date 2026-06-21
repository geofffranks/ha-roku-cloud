"""Test fixtures for roku_cloud."""
import sys
from pathlib import Path

# Ensure the repo's own custom_components/ is importable as `custom_components.*`
# regardless of how pytest is invoked.
_REPO_ROOT = Path(__file__).parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# Tests that load the integration (config-flow init, config-entry setup) must
# request the `enable_custom_integrations` fixture from
# pytest-homeassistant-custom-component explicitly in their signature. It is not
# autoused here: under pytest 9 + asyncio strict mode an autouse fixture that
# depends on it breaks the sync (non-hass) test modules.
