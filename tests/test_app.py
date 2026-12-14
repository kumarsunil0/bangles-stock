#!/usr/bin/env python3
"""Automated verification tests for Bangles Stock data, search aliases, and PWA assets."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import build_data

ROOT = Path(__file__).resolve().parent.parent


class BanglesStockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = build_data.build_stock_data()
        cls.data_js = (ROOT / "data.js").read_text(encoding="utf-8")
        cls.sw_js = (ROOT / "sw.js").read_text(encoding="utf-8")
        cls.index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))

    def test_totals_match_rtf(self) -> None:
        totals = self.data["totals"]
        self.assertEqual(totals["articles"], 16)
        self.assertEqual(totals["s24"], 272)
        self.assertEqual(totals["s26"], 239)
        self.assertEqual(totals["s28"], 301)
        self.assertEqual(totals["total"], 812)

    def test_every_article_and_row_math(self) -> None:
        sum_24 = sum_26 = sum_28 = sum_total = 0
        for article in self.data["articles"]:
            a24 = a26 = a28 = atot = 0
            for row in article["rows"]:
                self.assertEqual(row["s24"] + row["s26"] + row["s28"], row["total"])
                a24 += row["s24"]
                a26 += row["s26"]
                a28 += row["s28"]
                atot += row["total"]
            self.assertEqual(
                (a24, a26, a28, atot),
                (
                    article["totals"]["s24"],
                    article["totals"]["s26"],
                    article["totals"]["s28"],
                    article["totals"]["total"],
                ),
            )
            sum_24 += a24
            sum_26 += a26
            sum_28 += a28
            sum_total += atot
        self.assertEqual((sum_24, sum_26, sum_28, sum_total), (272, 239, 301, 812))

    def test_red_and_partial_colours_normalized(self) -> None:
        bhaijaan = next(a for a in self.data["articles"] if a["name"] == "Bhaijaan")
        colours_in_bhaijaan = {r["colour"]: r for r in bhaijaan["rows"]}
        self.assertIn("Laal / Red (लाल)", colours_in_bhaijaan)
        self.assertNotIn("Red", colours_in_bhaijaan)
        self.assertIn("Grey (ग्रे)", colours_in_bhaijaan)
        self.assertNotIn("Grey", colours_in_bhaijaan)
        self.assertEqual(colours_in_bhaijaan["Laal / Red (लाल)"]["rawNames"], ["Red"])

        yes_boss = next(a for a in self.data["articles"] if a["name"] == "Yes Boss")
        colours_in_yes = {r["colour"] for r in yes_boss["rows"]}
        self.assertIn("Safed / White (सफेद)", colours_in_yes)
        self.assertNotIn("White (WHITE)", colours_in_yes)

    def test_brij_lavender_merged_and_no_unclear_label(self) -> None:
        brij = next(a for a in self.data["articles"] if a["name"] == "Brij")
        brij_colours = {r["colour"]: r for r in brij["rows"]}
        self.assertNotIn("Unclear label*", brij_colours)
        self.assertIn("Lavender (लवेन्डर)", brij_colours)
        lav = brij_colours["Lavender (लवेन्डर)"]
        self.assertEqual((lav["s24"], lav["s26"], lav["s28"], lav["total"]), (2, 1, 2, 5))
        all_colour_ids = {c["id"] for c in self.data["colours"]}
        self.assertNotIn("unclear-label", all_colour_ids)

    def test_new_articles_and_colours_cataloged(self) -> None:
        articles_by_name = {a["name"]: a for a in self.data["articles"]}
        for name, expected in (
            ("Lotus", (23, 19, 21, 63)),
            ("Takkar", (25, 16, 31, 72)),
            ("Rishte", (15, 13, 14, 42)),
        ):
            self.assertIn(name, articles_by_name)
            t = articles_by_name[name]["totals"]
            self.assertEqual((t["s24"], t["s26"], t["s28"], t["total"]), expected)

        lotus_colours = {r["colour"]: r for r in articles_by_name["Lotus"]["rows"]}
        self.assertIn("Mor (मोर)", lotus_colours)
        self.assertIn("Milk Rose (मिल्क रोज)", lotus_colours)

        takkar_colours = {r["colour"]: r for r in articles_by_name["Takkar"]["rows"]}
        self.assertIn("Grey (ग्रे)", takkar_colours)
        self.assertIn("Mor Pankhi (मोर पंखी)", takkar_colours)
        self.assertIn("PL Multi (PL मल्टी)", takkar_colours)
        self.assertIn("Kabutari (कबूतरी)", takkar_colours)
        self.assertIn("Olive Green (ऑलीव ग्रीन)", takkar_colours)
        self.assertIn("T-Multi (T-मल्टी)", takkar_colours)

        for article in self.data["articles"]:
            for row in article["rows"]:
                for raw_name in row["rawNames"]:
                    self.assertIn(raw_name, build_data.COLOUR_CATALOG)

    def test_red_aliases_include_lal_and_laal(self) -> None:
        red = next(c for c in self.data["colours"] if c["id"] == "laal-red")
        for alias in ("lal", "laal", "red", "लाल"):
            self.assertIn(alias, red["primaryAliases"])

    def test_data_js_and_sw_version_synced(self) -> None:
        m_data = re.search(r'window\.STOCK_VERSION = "([a-f0-9]+)";', self.data_js)
        m_sw = re.search(r'const CACHE_NAME = "bangles-stock-([a-f0-9]+)";', self.sw_js)
        self.assertIsNotNone(m_data)
        self.assertIsNotNone(m_sw)
        self.assertEqual(m_data.group(1), m_sw.group(1))

    def test_all_precache_assets_and_icons_exist(self) -> None:
        m = re.search(r"const PRECACHE_ASSETS = \[(.*?)\];", self.sw_js, re.S)
        self.assertIsNotNone(m)
        assets = re.findall(r'"([^"]+)"', m.group(1))
        self.assertGreaterEqual(len(assets), 9)
        for asset in assets:
            if asset == "./":
                continue
            path = ROOT / asset.lstrip("./")
            self.assertTrue(path.exists(), f"Missing precache asset: {asset}")
            self.assertGreater(path.stat().st_size, 0, f"Empty precache asset: {asset}")

    def test_ios_pwa_meta_tags_and_manifest(self) -> None:
        self.assertIn('name="apple-mobile-web-app-capable" content="yes"', self.index_html)
        self.assertIn('rel="apple-touch-icon" href="./apple-touch-icon.png"', self.index_html)
        self.assertIn('rel="manifest" href="./manifest.webmanifest"', self.index_html)
        self.assertEqual(self.manifest["start_url"], "./")
        self.assertEqual(self.manifest["display"], "standalone")


if __name__ == "__main__":
    unittest.main()
