#!/usr/bin/env python3
"""Parse stock.rtf and generate data.js (and updated sw.js cache version) for the Bangles Stock web app."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RTF_PATH = ROOT / "stock.rtf"
DATA_JS_PATH = ROOT / "data.js"
SW_JS_PATH = ROOT / "sw.js"

# Canonical colour definitions:
# raw_name -> (id, display_name, primary_aliases, related_aliases, swatch_css)
COLOUR_CATALOG: dict[str, tuple[str, str, list[str], list[str], str]] = {
    "Aam (आम)": (
        "aam",
        "Aam (आम)",
        ["aam", "am", "आम"],
        ["mango", "yellow", "peela", "मैंगो"],
        "#F4B400",
    ),
    "Angoori (अंगूरी)": (
        "angoori",
        "Angoori (अंगूरी)",
        ["angoori", "anguri", "angoori hara", "अंगूरी", "अंगूरी हरा"],
        ["grape green", "light green", "green", "hara", "हरा"],
        "#9CCC65",
    ),
    "Angoori (अंगूरी / अंगूरी हरा)": (
        "angoori",
        "Angoori (अंगूरी)",
        ["angoori", "anguri", "angoori hara", "अंगूरी", "अंगूरी हरा"],
        ["grape green", "light green", "green", "hara", "हरा"],
        "#9CCC65",
    ),
    "Antic": (
        "antic",
        "Antic",
        ["antic", "antique", "antik", "एंटीक"],
        ["gold", "golden", "brass"],
        "#B08D57",
    ),
    "Baby Pink (बेबीपिंक)": (
        "baby-pink",
        "Baby Pink (बेबी पिंक)",
        ["baby pink", "babypink", "बेबीपिंक", "बेबी पिंक"],
        ["pink", "light pink", "gulabi", "गुलाबी", "पिंक"],
        "#F8BBD0",
    ),
    "Blue (बिलू / BLUE)": (
        "blue-neela",
        "Neela / Blue (नीला / ब्लू)",
        ["blue", "bilu", "neela", "nila", "ब्लू", "बिलू", "नीला"],
        [],
        "#2563EB",
    ),
    "Cola / Sky Blue (कोला / स्काई ब्लू)": (
        "cola-sky-blue",
        "Cola / Sky Blue (कोला / स्काई ब्लू)",
        ["cola", "sky blue", "skyblue", "कोला", "स्काई ब्लू"],
        ["aasmani", "asmani", "blue", "neela", "आसमानी", "ब्लू"],
        "#38BDF8",
    ),
    "Copper (कॉपर)": (
        "copper",
        "Copper (कॉपर)",
        ["copper", "koper", "copar", "कॉपर"],
        ["brown", "bronze", "tamba"],
        "#B87333",
    ),
    "Cream (क्रिम)": (
        "cream",
        "Cream (क्रीम)",
        ["cream", "creem", "krim", "kreem", "क्रीम", "क्रिम"],
        ["off white", "offwhite", "white", "safed"],
        "#F5EFE0",
    ),
    "Cream (क्रीम)": (
        "cream",
        "Cream (क्रीम)",
        ["cream", "creem", "krim", "kreem", "क्रीम", "क्रिम"],
        ["off white", "offwhite", "white", "safed"],
        "#F5EFE0",
    ),
    "D-Multi (D-मल्टी)": (
        "d-multi",
        "D-Multi (D-मल्टी)",
        ["d-multi", "d multi", "dmulti", "dark multi", "D-मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #991B1B, #1E3A8A, #166534, #B45309)",
    ),
    "Dhani (धानी)": (
        "dhani",
        "Dhani (धानी)",
        ["dhani", "dhaani", "धानी"],
        ["parrot green", "light green", "green", "hara", "हरा"],
        "#84CC16",
    ),
    "Firozi (फिरोजी)": (
        "firozi",
        "Firozi (फिरोजी)",
        ["firozi", "firoji", "ferozi", "pherozi", "फिरोजी", "फ़िरोज़ी"],
        ["turquoise", "sky blue", "blue"],
        "#06B6D4",
    ),
    "G+S": (
        "g-plus-s",
        "G+S",
        ["g+s", "gs", "g s"],
        ["gold silver", "golden silver", "gold", "silver"],
        "linear-gradient(135deg, #D4AF37 50%, #C0C0C0 50%)",
    ),
    "Gajari (गाजरी)": (
        "gajari",
        "Gajari (गाजरी)",
        ["gajari", "gajri", "gaajari", "गाजरी"],
        ["carrot", "peach", "coral", "pink", "orange"],
        "#FB7185",
    ),
    "Gold (गोल्ड)": (
        "gold",
        "Gold (गोल्ड)",
        ["gold", "sona", "गोल्ड"],
        ["golden", "sunehra", "गोल्डन"],
        "#D4AF37",
    ),
    "Gold (गोल्ड / GOLD)": (
        "gold",
        "Gold (गोल्ड)",
        ["gold", "sona", "गोल्ड"],
        ["golden", "sunehra", "गोल्डन"],
        "#D4AF37",
    ),
    "Golden (गोल्डन)": (
        "golden",
        "Golden (गोल्डन)",
        ["golden", "goldan", "sunehra", "गोल्डन"],
        ["gold", "sona", "गोल्ड"],
        "#EAB308",
    ),
    "Golden Multi (गो० मल्टी / G-मल्टी)": (
        "golden-multi",
        "Golden Multi (गो० मल्टी / G-मल्टी)",
        ["golden multi", "gold multi", "g-multi", "g multi", "gmulti", "गो० मल्टी", "गोल्डन मल्टी", "G-मल्टी"],
        ["multi", "gold", "golden", "मल्टी"],
        "linear-gradient(135deg, #FACC15, #EC4899, #22C55E, #3B82F6)",
    ),
    "Grey": (
        "grey",
        "Grey (ग्रे)",
        ["grey", "gray", "gre", "slati", "saleti", "ग्रे", "स्लेटी"],
        ["ash", "silver"],
        "#9CA3AF",
    ),
    "Grey (ग्रे)": (
        "grey",
        "Grey (ग्रे)",
        ["grey", "gray", "gre", "slati", "saleti", "ग्रे", "स्लेटी"],
        ["ash", "silver"],
        "#9CA3AF",
    ),
    "Grey (ग्रे कलर)": (
        "grey",
        "Grey (ग्रे)",
        ["grey", "gray", "gre", "slati", "saleti", "ग्रे", "स्लेटी"],
        ["ash", "silver"],
        "#9CA3AF",
    ),
    "Haldi (हल्दी)": (
        "haldi",
        "Haldi (हल्दी)",
        ["haldi", "haldee", "turmeric", "हल्दी"],
        ["yellow", "peela", "pila", "पीला"],
        "#FACC15",
    ),
    "Hara / Green (हरा)": (
        "hara-green",
        "Hara / Green (हरा)",
        ["hara", "haraa", "green", "हरा", "ग्रीन"],
        [],
        "#16A34A",
    ),
    "Kabutari (कबूतरी)": (
        "kabutari",
        "Kabutari (कबूतरी)",
        ["kabutari", "kabootari", "kabutri", "kabootri", "कबूतरी"],
        ["pigeon", "dove", "grey", "gray", "slati", "blue grey", "ग्रे"],
        "#94A3B8",
    ),
    "Kaiya (काईया)": (
        "kaiya",
        "Kaiya (काईया)",
        ["kaiya", "kaiyaa", "kai", "kaya", "काईया", "काइया", "काई"],
        ["dark green", "moss green", "bottle green", "green", "hara", "हरा"],
        "#166534",
    ),
    "L-Grey (L-ग्रे)": (
        "l-grey",
        "L-Grey (L-ग्रे)",
        ["l-grey", "l grey", "lgrey", "l-gray", "light grey", "light gray", "L-ग्रे"],
        ["grey", "gray", "ग्रे"],
        "#D1D5DB",
    ),
    "L-Multi (L-मल्टी)": (
        "l-multi",
        "L-Multi (L-मल्टी)",
        ["l-multi", "l multi", "lmulti", "light multi", "L-मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #F9A8D4, #FDE047, #86EFAC, #93C5FD)",
    ),
    "L-Purple / Purple (L-पर्पल / पर्पल)": (
        "l-purple-purple",
        "L-Purple / Purple (L-पर्पल / पर्पल)",
        ["l-purple", "l purple", "lpurple", "light purple", "purple", "parpal", "purpal", "L-पर्पल", "पर्पल", "परपल"],
        ["jamuni", "jaamuni", "baingani", "lavender", "violet", "जामुनी", "बैंगनी"],
        "#A855F7",
    ),
    "L-Surf (L-सर्फ)": (
        "l-surf",
        "L-Surf (L-सर्फ)",
        ["l-surf", "l surf", "lsurf", "light surf", "L-सर्फ"],
        ["surf", "light blue", "sky blue", "blue", "सर्फ"],
        "#7DD3FC",
    ),
    "L-Surf / Surf (L-सर्फ / सर्फ)": (
        "l-surf-surf",
        "L-Surf / Surf (L-सर्फ / सर्फ)",
        ["l-surf", "l surf", "lsurf", "light surf", "surf", "sarf", "L-सर्फ", "सर्फ"],
        ["sky blue", "light blue", "blue", "neela", "ब्लू"],
        "#38BDF8",
    ),
    "LPH": (
        "lph",
        "LPH",
        ["lph", "एलपीएच"],
        [],
        "#CBD5E1",
    ),
    "Laal / Red (लाल)": (
        "laal-red",
        "Laal / Red (लाल)",
        ["laal", "lal", "red", "लाल", "रेड"],
        [],
        "#DC2626",
    ),
    "Red": (
        "laal-red",
        "Laal / Red (लाल)",
        ["laal", "lal", "red", "लाल", "रेड"],
        [],
        "#DC2626",
    ),
    "Lavender (लवेन्डर)": (
        "lavender",
        "Lavender (लवेन्डर)",
        ["lavender", "lavendar", "लवेन्डर", "लैवेंडर"],
        ["light purple", "purple", "lilac", "पर्पल"],
        "#C4B5FD",
    ),
    "Mango (मैंगो)": (
        "mango",
        "Mango (मैंगो)",
        ["mango", "मैंगो"],
        ["aam", "am", "yellow", "peela", "आम"],
        "#F59E0B",
    ),
    "Mango (मैंगो / Mango)": (
        "mango",
        "Mango (मैंगो)",
        ["mango", "मैंगो"],
        ["aam", "am", "yellow", "peela", "आम"],
        "#F59E0B",
    ),
    "Mango Peela (मैंगो पीला)": (
        "mango-peela",
        "Mango Peela (मैंगो पीला)",
        ["mango peela", "mango pila", "mango yellow", "मैंगो पीला"],
        ["mango", "peela", "pila", "yellow", "aam", "मैंगो", "पीला"],
        "#FBBF24",
    ),
    "Maroon (मेहरून)": (
        "maroon",
        "Maroon (मेहरून)",
        ["maroon", "mehroon", "mahroon", "marun", "मेहरून", "मरून"],
        ["dark red", "red", "wine"],
        "#7F1D1D",
    ),
    "Mehndi (मेंहदी)": (
        "mehndi",
        "Mehndi (मेहंदी)",
        ["mehndi", "mehendi", "mehandi", "mahandi", "मेहंदी", "मेंहदी", "मेहन्दी"],
        ["henna", "olive green", "green", "hara"],
        "#65A30D",
    ),
    "Mehndi (मेहंदी)": (
        "mehndi",
        "Mehndi (मेहंदी)",
        ["mehndi", "mehendi", "mehandi", "mahandi", "मेहंदी", "मेंहदी", "मेहन्दी"],
        ["henna", "olive green", "green", "hara"],
        "#65A30D",
    ),
    "Mehndi (मेहन्दी)": (
        "mehndi",
        "Mehndi (मेहंदी)",
        ["mehndi", "mehendi", "mehandi", "mahandi", "मेहंदी", "मेंहदी", "मेहन्दी"],
        ["henna", "olive green", "green", "hara"],
        "#65A30D",
    ),
    "Milk Rose (मिल्क रोज)": (
        "milk-rose",
        "Milk Rose (मिल्क रोज)",
        ["milk rose", "milkrose", "मिल्क रोज", "मिल्क रोज़"],
        ["rose", "pink", "baby pink", "light pink", "gulabi", "गुलाबी", "पिंक", "रोज"],
        "#FBCFE8",
    ),
    "Mor (मोर)": (
        "mor",
        "Mor (मोर)",
        ["mor", "morr", "मोर"],
        ["peacock", "mor pankhi", "teal", "blue", "green"],
        "#0F766E",
    ),
    "Mor (मोर कलर)": (
        "mor",
        "Mor (मोर)",
        ["mor", "morr", "मोर"],
        ["peacock", "mor pankhi", "teal", "blue", "green"],
        "#0F766E",
    ),
    "Mor Pankhi (मोर पंखी)": (
        "mor-pankhi",
        "Mor Pankhi (मोर पंखी)",
        ["mor pankhi", "morpankhi", "मोर पंखी", "मोरपंखी"],
        ["mor", "peacock", "peacock blue", "peacock green", "teal", "मोर"],
        "#0D9488",
    ),
    "Mor Pankhi (मोरपंखी)": (
        "mor-pankhi",
        "Mor Pankhi (मोर पंखी)",
        ["mor pankhi", "morpankhi", "मोर पंखी", "मोरपंखी"],
        ["mor", "peacock", "peacock blue", "peacock green", "teal", "मोर"],
        "#0D9488",
    ),
    "Multi (मल्टी)": (
        "multi",
        "Multi (मल्टी)",
        ["multi", "multicolor", "multicolour", "malti", "मल्टी"],
        ["rainbow", "satrangi", "mix"],
        "linear-gradient(135deg, #EF4444, #F59E0B, #10B981, #3B82F6, #8B5CF6)",
    ),
    "Navy Blue (नेवी बिलू / N Blue)": (
        "navy-blue",
        "Navy Blue (नेवी ब्लू)",
        ["navy blue", "navy", "n blue", "nevi blue", "nevi bilu", "नेवी ब्लू", "नेवी बिलू"],
        ["dark blue", "blue", "neela", "ब्लू", "नीला"],
        "#1E3A8A",
    ),
    "Navy Blue (नेवी ब्लू)": (
        "navy-blue",
        "Navy Blue (नेवी ब्लू)",
        ["navy blue", "navy", "n blue", "nevi blue", "nevi bilu", "नेवी ब्लू", "नेवी बिलू"],
        ["dark blue", "blue", "neela", "ब्लू", "नीला"],
        "#1E3A8A",
    ),
    "New Multi (न्यू मल्टी)": (
        "new-multi",
        "New Multi (न्यू मल्टी)",
        ["new multi", "newmulti", "न्यू मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #EC4899, #F97316, #22C55E, #06B6D4)",
    ),
    "Olive Green (ऑलीव ग्रीन)": (
        "olive-green",
        "Olive Green (ऑलीव ग्रीन)",
        ["olive green", "olive", "olivegreen", "ऑलीव ग्रीन", "ऑलिव ग्रीन", "ओलिव ग्रीन"],
        ["green", "hara", "mehndi", "dark green", "हरा", "ग्रीन"],
        "#6B8E23",
    ),
    "Orange (ऑरेन्ज)": (
        "orange",
        "Orange (ऑरेन्ज)",
        ["orange", "orenj", "oranj", "narangi", "santari", "santara", "ऑरेन्ज", "ऑरेंज", "नारंगी", "संतरी"],
        ["kesari", "bhagwa"],
        "#F97316",
    ),
    "PL Multi (PL मल्टी)": (
        "pl-multi",
        "PL Multi (PL मल्टी)",
        ["pl multi", "pl-multi", "plmulti", "PL मल्टी", "PL-मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #A855F7, #EC4899, #F59E0B, #10B981)",
    ),
    "PL-Multi (PL-मल्टी)": (
        "pl-multi",
        "PL Multi (PL मल्टी)",
        ["pl multi", "pl-multi", "plmulti", "PL मल्टी", "PL-मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #A855F7, #EC4899, #F59E0B, #10B981)",
    ),
    "Peach (पिच)": (
        "peach",
        "Peach (पीच)",
        ["peach", "peech", "pich", "पीच", "पिच"],
        ["light orange", "gajari", "pink"],
        "#FDBA74",
    ),
    "Peach (पीच)": (
        "peach",
        "Peach (पीच)",
        ["peach", "peech", "pich", "पीच", "पिच"],
        ["light orange", "gajari", "pink"],
        "#FDBA74",
    ),
    "Peach-L (पिच-L)": (
        "peach-l",
        "Peach-L (पिच-L)",
        ["peach-l", "peach l", "peachl", "light peach", "पिच-L", "पीच-L"],
        ["peach", "peech", "pich", "light orange", "gajari", "pink", "पीच", "पिच"],
        "#FED7AA",
    ),
    "Peacock (पीकोक)": (
        "peacock",
        "Peacock (पीकोक)",
        ["peacock", "pikok", "पीकोक", "पीकॉक"],
        ["mor", "mor pankhi", "teal", "मोर"],
        "#0E7490",
    ),
    "Peela (पीला)": (
        "peela-yellow",
        "Peela / Yellow (पीला)",
        ["peela", "pila", "yellow", "yello", "पीला", "येलो"],
        ["haldi", "हल्दी"],
        "#EAB308",
    ),
    "Peela / Yellow (पीला)": (
        "peela-yellow",
        "Peela / Yellow (पीला)",
        ["peela", "pila", "yellow", "yello", "पीला", "येलो"],
        ["haldi", "हल्दी"],
        "#EAB308",
    ),
    "Pepsi (पेप्सी)": (
        "pepsi",
        "Pepsi (पेप्सी)",
        ["pepsi", "pepsi blue", "पेप्सी"],
        ["blue", "royal blue", "neela", "ब्लू"],
        "#1D4ED8",
    ),
    "Pink (पिंक)": (
        "pink",
        "Pink (पिंक)",
        ["pink", "gulabi", "gulaabi", "पिंक", "गुलाबी"],
        [],
        "#EC4899",
    ),
    "Pista (पिस्ता)": (
        "pista",
        "Pista (पिस्ता)",
        ["pista", "pishta", "pistachio", "पिस्ता"],
        ["light green", "green", "hara", "हरा"],
        "#A3E635",
    ),
    "Purple (परपल)": (
        "purple",
        "Purple (पर्पल)",
        ["purple", "parpal", "purpal", "jamuni", "jaamuni", "baingani", "पर्पल", "परपल", "जामुनी", "बैंगनी"],
        ["violet"],
        "#9333EA",
    ),
    "Purple (पर्पल)": (
        "purple",
        "Purple (पर्पल)",
        ["purple", "parpal", "purpal", "jamuni", "jaamuni", "baingani", "पर्पल", "परपल", "जामुनी", "बैंगनी"],
        ["violet"],
        "#9333EA",
    ),
    "Pyaji (प्याजी)": (
        "pyaji",
        "Pyaji (प्याजी)",
        ["pyaji", "pyaaji", "piazi", "pyazi", "प्याजी", "प्याज़ी"],
        ["onion", "onion pink", "mauve", "pink"],
        "#D946EF",
    ),
    "Radium (रेडियम)": (
        "radium",
        "Radium (रेडियम)",
        ["radium", "radiam", "रेडियम"],
        ["neon", "neon green", "fluorescent"],
        "#4ADE80",
    ),
    "Rani (रानी)": (
        "rani",
        "Rani (रानी)",
        ["rani", "raani", "rani pink", "रानी", "रानी पिंक"],
        ["magenta", "dark pink", "hot pink", "pink", "gulabi", "पिंक"],
        "#DB2777",
    ),
    "Rose (ROSE)": (
        "rose",
        "Rose (रोज़)",
        ["rose", "roj", "gulab", "रोज", "रोज़", "गुलाब"],
        ["pink", "gulabi", "पिंक"],
        "#F43F5E",
    ),
    "Safed / White (सफेद)": (
        "safed-white",
        "Safed / White (सफेद)",
        ["safed", "saphed", "white", "सफेद", "सफ़ेद", "व्हाइट"],
        ["ujala"],
        "#F9FAFB",
    ),
    "White (WHITE)": (
        "safed-white",
        "Safed / White (सफेद)",
        ["safed", "saphed", "white", "सफेद", "सफ़ेद", "व्हाइट"],
        ["ujala"],
        "#F9FAFB",
    ),
    "Santro (सेन्ट्रो)": (
        "santro",
        "Santro (सेन्ट्रो)",
        ["santro", "sentro", "centro", "सेन्ट्रो", "सैन्ट्रो"],
        ["silver", "grey"],
        "#64748B",
    ),
    "Santro (सैन्ट्रो)": (
        "santro",
        "Santro (सेन्ट्रो)",
        ["santro", "sentro", "centro", "सेन्ट्रो", "सैन्ट्रो"],
        ["silver", "grey"],
        "#64748B",
    ),
    "Santro (सेन्ट्रो / सैन्ट्रो)": (
        "santro",
        "Santro (सेन्ट्रो)",
        ["santro", "sentro", "centro", "सेन्ट्रो", "सैन्ट्रो"],
        ["silver", "grey"],
        "#64748B",
    ),
    "Strawberry (स्ट्राबेरी)": (
        "strawberry",
        "Strawberry (स्ट्राबेरी)",
        ["strawberry", "stroberi", "straberry", "स्ट्राबेरी", "स्ट्रोबेरी", "स्ट्रॉबेरी"],
        ["pink", "red", "laal", "lal"],
        "#E11D48",
    ),
    "Strawberry (स्ट्रोबेरी)": (
        "strawberry",
        "Strawberry (स्ट्राबेरी)",
        ["strawberry", "stroberi", "straberry", "स्ट्राबेरी", "स्ट्रोबेरी", "स्ट्रॉबेरी"],
        ["pink", "red", "laal", "lal"],
        "#E11D48",
    ),
    "Surf (सर्फ)": (
        "surf",
        "Surf (सर्फ)",
        ["surf", "sarf", "सर्फ"],
        ["surf blue", "sky blue", "blue", "neela", "ब्लू"],
        "#0EA5E9",
    ),
    "T-Multi (T-मल्टी)": (
        "t-multi",
        "T-Multi (T-मल्टी)",
        ["t-multi", "t multi", "tmulti", "T-मल्टी", "T मल्टी"],
        ["multi", "multicolor", "multicolour", "मल्टी"],
        "linear-gradient(135deg, #14B8A6, #F59E0B, #EC4899, #6366F1)",
    ),
    "Tamatari (टमाटरी)": (
        "tamatari",
        "Tamatari (टमाटरी)",
        ["tamatari", "tamatar", "tamatri", "tomato", "टमाटरी", "टमाटर"],
        ["tomato red", "red", "laal", "lal", "लाल"],
        "#EF4444",
    ),
    "Totai (तोतई)": (
        "totai",
        "Totai (तोतई)",
        ["totai", "totayi", "tota", "parrot", "तोतई", "तोता"],
        ["parrot green", "green", "hara", "हरा"],
        "#22C55E",
    ),
    "Turkis (टर्किस)": (
        "turkis",
        "Turkis (टर्किस)",
        ["turkis", "turkish", "turquoise", "टर्किस", "टर्किश"],
        ["firozi", "teal", "blue"],
        "#14B8A6",
    ),
    "Unclear label*": (
        "unclear-label",
        "Unclear label*",
        ["unclear", "unclear label", "unknown"],
        ["other"],
        "#9CA3AF",
    ),
    "Wine (वाईन)": (
        "wine",
        "Wine (वाईन)",
        ["wine", "wain", "vain", "वाईन", "वाइन"],
        ["burgundy", "maroon", "dark purple"],
        "#6B214A",
    ),
}


class StockHTMLParser(HTMLParser):
    """Extract article headings and tables from textutil HTML output."""

    def __init__(self) -> None:
        super().__init__()
        self.in_p = False
        self.in_table = False
        self.in_tr = False
        self.in_td = False
        self.p_buf: list[str] = []
        self.td_buf: list[str] = []
        self.tr: list[str] = []
        self.table: list[list[str]] = []
        self.items: list[tuple[str, object]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.in_table = True
            self.table = []
        elif tag == "tr" and self.in_table:
            self.in_tr = True
            self.tr = []
        elif tag in ("td", "th") and self.in_tr:
            self.in_td = True
            self.td_buf = []
        elif tag == "p" and not self.in_table:
            self.in_p = True
            self.p_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "table" and self.in_table:
            self.in_table = False
            self.items.append(("table", self.table))
        elif tag == "tr" and self.in_tr:
            self.in_tr = False
            self.table.append(self.tr)
        elif tag in ("td", "th") and self.in_td:
            self.in_td = False
            self.tr.append(" ".join("".join(self.td_buf).split()))
        elif tag == "p" and self.in_p:
            self.in_p = False
            text = " ".join("".join(self.p_buf).split())
            if text:
                self.items.append(("p", text))

    def handle_data(self, data: str) -> None:
        if self.in_td:
            self.td_buf.append(data)
        elif self.in_p:
            self.p_buf.append(data)


def normalize_colour(raw_name: str) -> tuple[str, str, list[str], list[str], str]:
    """Return canonical colour metadata; gracefully falls back for unseen colours."""
    if raw_name in COLOUR_CATALOG:
        return COLOUR_CATALOG[raw_name]
    slug = re.sub(r"[^a-z0-9]+", "-", raw_name.lower()).strip("-") or "colour"
    words = [w for w in re.split(r"[\s/()]+", raw_name.lower()) if w]
    return (slug, raw_name, [raw_name.lower(), *words], [], "#9CA3AF")


def parse_rtf_to_html(rtf_path: Path) -> str:
    """Convert RTF to HTML using macOS textutil."""
    result = subprocess.run(
        ["textutil", "-convert", "html", "-stdout", str(rtf_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def build_stock_data(rtf_path: Path = RTF_PATH) -> dict:
    """Parse stock.rtf and build normalized structured inventory dictionary."""
    html_text = parse_rtf_to_html(rtf_path)
    parser = StockHTMLParser()
    parser.feed(html_text)

    articles_raw: list[tuple[str, list[list[str]]]] = []
    current_article: str | None = None
    for kind, value in parser.items:
        if kind == "p":
            current_article = str(value)
        elif kind == "table":
            if current_article is None:
                raise ValueError("Found table without preceding article name")
            articles_raw.append((current_article, value))  # type: ignore[arg-type]
            current_article = None

    articles = []
    colours_index: dict[str, dict] = {}
    grand_24 = grand_26 = grand_28 = grand_total = 0

    for idx, (article_name, rows) in enumerate(articles_raw):
        if len(rows) < 2 or rows[0] != ["Colour", "2.4", "2.6", "2.8", "Total"]:
            raise ValueError(f"Unexpected table header in article {article_name!r}: {rows[:1]}")

        merged_rows: dict[str, dict] = {}
        row_order: list[str] = []
        s24 = s26 = s28 = st = 0

        for row in rows[1:-1]:
            if len(row) != 5:
                raise ValueError(f"Unexpected column count in {article_name!r}: {row}")
            raw_colour = row[0]
            b24, b26, b28, btot = int(row[1]), int(row[2]), int(row[3]), int(row[4])
            if b24 + b26 + b28 != btot:
                raise ValueError(f"Row sum mismatch in {article_name!r}: {row}")

            cid, display, primary_aliases, related_aliases, swatch = normalize_colour(raw_colour)
            if cid not in merged_rows:
                merged_rows[cid] = {
                    "colourId": cid,
                    "colour": display,
                    "rawNames": [raw_colour],
                    "s24": b24,
                    "s26": b26,
                    "s28": b28,
                    "total": btot,
                }
                row_order.append(cid)
            else:
                merged_rows[cid]["rawNames"].append(raw_colour)
                merged_rows[cid]["s24"] += b24
                merged_rows[cid]["s26"] += b26
                merged_rows[cid]["s28"] += b28
                merged_rows[cid]["total"] += btot

            if cid not in colours_index:
                colours_index[cid] = {
                    "id": cid,
                    "display": display,
                    "primaryAliases": list(dict.fromkeys([display.lower(), *primary_aliases])),
                    "relatedAliases": list(dict.fromkeys(related_aliases)),
                    "swatch": swatch,
                    "s24": 0,
                    "s26": 0,
                    "s28": 0,
                    "total": 0,
                }
            colours_index[cid]["s24"] += b24
            colours_index[cid]["s26"] += b26
            colours_index[cid]["s28"] += b28
            colours_index[cid]["total"] += btot

            s24 += b24
            s26 += b26
            s28 += b28
            st += btot

        total_row = rows[-1]
        if total_row[0] != "Total" or (s24, s26, s28, st) != (
            int(total_row[1]),
            int(total_row[2]),
            int(total_row[3]),
            int(total_row[4]),
        ):
            raise ValueError(f"Article total mismatch in {article_name!r}: {(s24, s26, s28, st)} vs {total_row}")

        article_id = re.sub(r"[^a-z0-9]+", "-", article_name.lower()).strip("-") or f"article-{idx}"
        articles.append(
            {
                "id": article_id,
                "name": article_name,
                "totals": {"s24": s24, "s26": s26, "s28": s28, "total": st},
                "rows": [merged_rows[cid] for cid in row_order],
            }
        )
        grand_24 += s24
        grand_26 += s26
        grand_28 += s28
        grand_total += st

    colours = sorted(colours_index.values(), key=lambda c: c["display"].lower())
    return {
        "totals": {
            "articles": len(articles),
            "colours": len(colours),
            "s24": grand_24,
            "s26": grand_26,
            "s28": grand_28,
            "total": grand_total,
        },
        "colours": colours,
        "articles": articles,
    }


def write_outputs(data: dict) -> str:
    """Write data.js and bump CACHE_VERSION in sw.js if present."""
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    hasher = hashlib.sha256(b"sw-v2:" + payload.encode("utf-8"))
    for asset_name in ("index.html", "styles.css", "app.js"):
        asset_path = ROOT / asset_name
        if asset_path.exists():
            hasher.update(asset_path.read_bytes())
    digest = hasher.hexdigest()[:10]
    data_js = (
        "// Auto-generated from stock.rtf by build_data.py — do not edit manually.\n"
        f'window.STOCK_VERSION = "{digest}";\n'
        f"window.STOCK_DATA = {payload};\n"
    )
    DATA_JS_PATH.write_text(data_js, encoding="utf-8")

    if SW_JS_PATH.exists():
        sw_text = SW_JS_PATH.read_text(encoding="utf-8")
        new_sw = re.sub(
            r'const CACHE_NAME = "bangles-stock-[^"]+";',
            f'const CACHE_NAME = "bangles-stock-{digest}";',
            sw_text,
        )
        if new_sw != sw_text:
            SW_JS_PATH.write_text(new_sw, encoding="utf-8")
    return digest


def main() -> int:
    data = build_stock_data()
    digest = write_outputs(data)
    t = data["totals"]
    print(
        f"Generated data.js (v={digest}): {t['articles']} articles, "
        f"{t['colours']} unique colours, {t['total']} boxes "
        f"(2.4: {t['s24']}, 2.6: {t['s26']}, 2.8: {t['s28']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
