import asyncio
import unittest

from services.design_template import DesignTemplateService
from services.part import PartService


class BattleRegistryTests(unittest.TestCase):
    def test_templates_reference_parts_in_the_parts_registry(self):
        parts = asyncio.run(PartService().list_parts())
        templates = asyncio.run(DesignTemplateService().list_design_templates())
        part_ids = {part["part.id"] for part in parts}

        for template in templates:
            with self.subTest(template=template["name"]):
                self.assertTrue(template["parts"])
                for part in template["parts"].values():
                    self.assertIn(part["part.id"], part_ids)

    def test_system_user_template_mappings_cover_the_registered_templates(self):
        from admin.provision_system_users import DESIGN_TEMPLATE_NAMES_TO_SYSTEM_USER_NAMES

        templates = asyncio.run(DesignTemplateService().list_design_templates())

        self.assertEqual(
            {template["name"] for template in templates},
            set(DESIGN_TEMPLATE_NAMES_TO_SYSTEM_USER_NAMES),
        )