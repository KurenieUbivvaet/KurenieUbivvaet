#!/usr/bin/env python3
"""Build the SVG artwork for the KurenieUbivvaet GitHub profile.

No third-party packages are required. Run:

    python scripts/build_assets.py            # rebuild from scripts/stats.json
    python scripts/build_assets.py --fetch    # refresh numbers from the GitHub API

The GitHub Actions workflow runs the --fetch variant once a day.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
STATS_FILE = ROOT / "scripts" / "stats.json"
DEFAULT_USER = "KurenieUbivvaet"

SANS = "'Segoe UI', 'Inter', 'Helvetica Neue', Arial, sans-serif"
MONO = "'Cascadia Code', 'JetBrains Mono', 'Fira Code', Consolas, monospace"

THEMES = {
    "dark": {
        "bg": "#070B14",
        "bg2": "#0C1526",
        "card": "#0B1422",
        "card2": "#0F1B2F",
        "border": "#24344F",
        "text": "#F1F5F9",
        "muted": "#93A5BE",
        "grid": "#7DD3FC",
        "grid_opacity": "0.05",
        "a1": "#22D3EE",
        "a2": "#A78BFA",
        "a3": "#34D399",
        "amber": "#FBBF24",
        "pink": "#F472B6",
        "term_bg": "#050912",
        "term_bg2": "#081120",
        "term_border": "#1E2D45",
        "shadow": "#000000",
        "shadow_opacity": "0.45",
        "glow1": "0.30",
        "glow2": "0.22",
        "scan_opacity": "0.30",
        "chip_fill": "#0B1628",
        "tile_fill": "#0E1A2E",
        "big_number_opacity": "0.09",
    },
    "light": {
        "bg": "#F4F8FD",
        "bg2": "#E7F1FC",
        "card": "#FFFFFF",
        "card2": "#F7FAFF",
        "border": "#D6E2F1",
        "text": "#0B1220",
        "muted": "#53627A",
        "grid": "#0F172A",
        "grid_opacity": "0.04",
        "a1": "#0891B2",
        "a2": "#7C3AED",
        "a3": "#059669",
        "amber": "#D97706",
        "pink": "#DB2777",
        "term_bg": "#FFFFFF",
        "term_bg2": "#F8FBFF",
        "term_border": "#D5E1F0",
        "shadow": "#0F172A",
        "shadow_opacity": "0.10",
        "glow1": "0.16",
        "glow2": "0.12",
        "scan_opacity": "0.16",
        "chip_fill": "#FFFFFF",
        "tile_fill": "#F7FAFF",
        "big_number_opacity": "0.08",
    },
}

CSS = """
@keyframes blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .25; } }
.blink { animation: blink 1.15s steps(1, end) infinite; }
.pulse { animation: pulse 2.4s ease-in-out infinite; }
"""

PROJECTS = [
    {
        "slug": "reboot",
        "label": "WINDOWS AUTOMATION",
        "title": "RebootAppScript",
        "desc": "Супервизор для Windows-приложений: перезапуск по расписанию, логи, установка одним файлом.",
        "chips": ["Python", "Task Scheduler", "Windows"],
        "url": "https://github.com/KurenieUbivvaet/RebootAppScript",
        "accent": "a1",
        "accent2": "a2",
        "icon": "reboot",
    },
    {
        "slug": "camera",
        "label": "CCTV INTEGRATION",
        "title": "Camera-Monitoring-API",
        "desc": "Дашборд и API для камер Hikvision, Macroscop и TRASSIR: FastAPI, health-метрики, стресс-тест.",
        "chips": ["FastAPI", "AsyncIO", "CCTV"],
        "url": "https://github.com/KurenieUbivvaet/Camera-Monitoring-API",
        "accent": "a2",
        "accent2": "a1",
        "icon": "camera",
    },
    {
        "slug": "beton",
        "label": "DESKTOP / ACCOUNTING",
        "title": "Beton",
        "desc": "Настольная система учёта заказов и склада: WinForms, Entity Framework Core, SQL Server.",
        "chips": ["C#", "WinForms", "EF Core"],
        "url": "https://github.com/KurenieUbivvaet/Beton",
        "accent": "amber",
        "accent2": "pink",
        "icon": "desktop",
    },
    {
        "slug": "telegram",
        "label": "TELEGRAM BOT",
        "title": "CameraControlTG",
        "desc": "Бот на aiogram для управления камерами Macroscop прямо из мессенджера.",
        "chips": ["aiogram", "Telegram", "Macroscop"],
        "url": "https://github.com/KurenieUbivvaet/CameraControlTG",
        "accent": "pink",
        "accent2": "a2",
        "icon": "send",
    },
]

CATEGORY_MAP = {
    "Python": "Python",
    "C#": "C#",
    "Go": "Go",
    "HTML": "HTML/CSS/JS",
    "CSS": "HTML/CSS/JS",
    "JavaScript": "HTML/CSS/JS",
    "TypeScript": "HTML/CSS/JS",
    "SCSS": "HTML/CSS/JS",
    "Vue": "HTML/CSS/JS",
    "Batchfile": "Batch/PowerShell",
    "PowerShell": "Batch/PowerShell",
    "Shell": "Batch/PowerShell",
    "Dockerfile": "Batch/PowerShell",
}
LANG_COLORS = {
    "Python": "#3572A5",
    "C#": "#178600",
    "HTML/CSS/JS": "#E34C26",
    "Batch/PowerShell": "#89E051",
    "Go": "#00ADD8",
    "Other": "#8B5CF6",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def theme_grid(t: dict, width: int, height: int, id_: str = "clip") -> str:
    return f'<pattern id="grid" width="38" height="38" patternUnits="userSpaceOnUse"><path d="M38 0H0V38" fill="none" stroke="{t["grid"]}" stroke-width="1"/></pattern>'


def hero_svg(t: dict) -> str:
    p = PROJECTS
    status_x, status_y = 70, 40
    chip_data = [("Python", 92), ("FastAPI", 96), ("aiogram", 98), ("Docker", 94), ("C#", 58), ("Go", 54)]
    chips = []
    cx = 70
    for label, width in chip_data:
        chips.append(
            f'<rect x="{cx}" y="354" width="{width}" height="32" rx="16" fill="{t["a1"]}" fill-opacity="0.07" stroke="{t["a1"]}" stroke-opacity="0.35"/>'
            f'<text x="{cx + 18}" y="375" font-family="{SANS}" font-size="13" font-weight="600" fill="{t["text"]}" opacity="0.92">{esc(label)}</text>'
        )
        cx += width + 10

    lines = [
        ("$", "whoami", "cmd"),
        ("", "mikhail :: python engineer", "out"),
        ("$", "cat stack.yaml", "cmd"),
        ("", "python: fastapi · aiogram", "out"),
        ("", "c#: winforms · ef-core", "out"),
        ("", "go: grpc · docker", "out"),
        ("$", "./ship --watch cctv", "cmd"),
        ("", "[ok] deployed — runs by itself", "ok"),
    ]
    term_lines = []
    y = 130
    for prompt, text, kind in lines:
        if kind == "cmd":
            term_lines.append(
                f'<text x="796" y="{y}" font-family="{MONO}" font-size="13.2"><tspan fill="{t["a3"]}">$</tspan><tspan fill="{t["text"]}" dx="7">{esc(text)}</tspan></text>'
            )
        elif kind == "ok":
            term_lines.append(
                f'<text x="796" y="{y}" font-family="{MONO}" font-size="13.2" fill="{t["a3"]}">{esc(text)}</text>'
            )
        else:
            term_lines.append(
                f'<text x="796" y="{y}" font-family="{MONO}" font-size="13.2" fill="{t["muted"]}">{esc(text)}</text>'
            )
        y += 26
    # waiting prompt with a blinking caret
    term_lines.append(
        f'<text x="796" y="{y}" font-family="{MONO}" font-size="13.2" fill="{t["a3"]}">$</text>'
        f'<rect class="blink" x="814" y="{y - 14}" width="8" height="16" rx="1.5" fill="{t["a1"]}"/>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="430" viewBox="0 0 1200 430" role="img" aria-labelledby="title desc">
<title id="title">Mikhail / KurenieUbivvaet — Python-инженер</title>
<desc id="desc">Курение убивает. Хардкод — тоже. Python-инженер: автоматизация, интеграции, Telegram-боты, микросервисы.</desc>
<style>{CSS}</style>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{t["bg"]}"/>
    <stop offset="1" stop-color="{t["bg2"]}"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t["a1"]}"/>
    <stop offset="0.55" stop-color="{t["a2"]}"/>
    <stop offset="1" stop-color="{t["pink"]}"/>
  </linearGradient>
  <linearGradient id="term" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{t["term_bg"]}"/>
    <stop offset="1" stop-color="{t["term_bg2"]}"/>
  </linearGradient>
  <linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t["a1"]}" stop-opacity="0"/>
    <stop offset="0.5" stop-color="{t["a1"]}"/>
    <stop offset="1" stop-color="{t["a1"]}" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="glow1" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{t["a1"]}" stop-opacity="{t["glow1"]}"/>
    <stop offset="1" stop-color="{t["a1"]}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glow2" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{t["a2"]}" stop-opacity="{t["glow2"]}"/>
    <stop offset="1" stop-color="{t["a2"]}" stop-opacity="0"/>
  </radialGradient>
  {theme_grid(t, 1200, 430)}
  <clipPath id="clip"><rect width="1200" height="430" rx="28"/></clipPath>
</defs>
<g clip-path="url(#clip)">
  <rect width="1200" height="430" fill="url(#bg)"/>
  <rect width="1200" height="430" fill="url(#grid)" opacity="{t["grid_opacity"]}"/>
  <circle cx="1030" cy="105" r="330" fill="url(#glow1)">
    <animate attributeName="opacity" values="0.75;1;0.75" dur="9s" repeatCount="indefinite"/>
  </circle>
  <circle cx="930" cy="420" r="310" fill="url(#glow2)">
    <animate attributeName="opacity" values="1;0.7;1" dur="11s" repeatCount="indefinite"/>
  </circle>
  <g fill="none" stroke="{t["a1"]}" stroke-width="1" opacity="0.12">
    <circle cx="1030" cy="105" r="150"/>
    <circle cx="1030" cy="105" r="195"/>
    <circle cx="1030" cy="105" r="240"/>
  </g>
  <path d="M1128 26 H1162 V60" fill="none" stroke="{t["a1"]}" stroke-width="2" opacity="0.45"/>
  <path d="M38 404 V372 H70" fill="none" stroke="{t["a2"]}" stroke-width="2" opacity="0.45"/>
  <rect x="0" y="0" width="1200" height="2" fill="url(#scan)" opacity="{t["scan_opacity"]}">
    <animate attributeName="y" from="-6" to="436" dur="11s" repeatCount="indefinite"/>
  </rect>

  <rect x="{status_x}" y="{status_y}" width="236" height="30" rx="15" fill="{t["a3"]}" fill-opacity="0.09" stroke="{t["a3"]}" stroke-opacity="0.35"/>
  <circle class="pulse" cx="{status_x + 18}" cy="{status_y + 15}" r="4" fill="{t["a3"]}"/>
  <text x="{status_x + 32}" y="{status_y + 19.5}" font-family="{SANS}" font-size="11.5" font-weight="700" letter-spacing="1.7" fill="{t["a3"]}">OPEN TO COLLABORATION</text>

  <text x="70" y="108" font-family="{MONO}" font-size="14" fill="{t["a1"]}" opacity="0.95">@KurenieUbivvaet</text>

  <text x="68" y="190" font-family="{SANS}" font-size="62" font-weight="800" letter-spacing="1" fill="{t["text"]}">КУРЕНИЕ УБИВАЕТ.</text>
  <text x="68" y="258" font-family="{SANS}" font-size="62" font-weight="800" letter-spacing="1" fill="url(#accent)">ХАРДКОД — ТОЖЕ.</text>

  <text x="70" y="300" font-family="{SANS}" font-size="18.5" fill="{t["muted"]}"><tspan fill="{t["text"]}" font-weight="600">Mikhail — Python-инженер.</tspan><tspan dx="5">Автоматизирую рутину, интегрирую системы</tspan></text>
  <text x="70" y="327" font-family="{SANS}" font-size="18.5" fill="{t["muted"]}">и пишу код, который работает без меня.</text>

  <g>{''.join(chips)}</g>

  <g>
    <animateTransform attributeName="transform" type="translate" values="0 0; 0 -8; 0 0" dur="7s" repeatCount="indefinite"/>
    <rect x="784" y="68" width="372" height="302" rx="18" fill="{t["shadow"]}" opacity="{t["shadow_opacity"]}"/>
    <rect x="772" y="58" width="372" height="302" rx="18" fill="url(#term)" stroke="{t["term_border"]}"/>
    <line x1="772" y1="96" x2="1144" y2="96" stroke="{t["term_border"]}"/>
    <circle cx="796" cy="77" r="4.2" fill="#FF5F57"/>
    <circle cx="812" cy="77" r="4.2" fill="#FEBC2E"/>
    <circle cx="828" cy="77" r="4.2" fill="#28C840"/>
    <text x="852" y="81.5" font-family="{MONO}" font-size="12" fill="{t["muted"]}">mikhail@github — zsh</text>
    {''.join(term_lines)}
  </g>
</g>
</svg>
'''


def icon_markup(kind: str, cx: float, cy: float, t: dict, color: str) -> str:
    if kind == "reboot":
        return (
            f'<g transform="translate({cx - 19} {cy - 19}) scale(2.35)" fill="{color}">'
            '<path d="M11.534 7h3.932a.25.25 0 0 1 .192.41l-1.966 2.36a.25.25 0 0 1-.384 0l-1.966-2.36a.25.25 0 0 1 .192-.41zm-11 2h3.932a.25.25 0 0 0 .192-.41L2.692 6.23a.25.25 0 0 0-.384 0L.342 8.59A.25.25 0 0 0 .534 9z"/>'
            '<path fill-rule="evenodd" d="M8 3c-1.552 0-2.94.707-3.857 1.818a.5.5 0 1 1-.771-.636A6.002 6.002 0 0 1 13.917 7H12.9A5.002 5.002 0 0 0 8 3zM3.1 9a5.002 5.002 0 0 0 8.757 2.182.5.5 0 1 1 .771.636A6.002 6.002 0 0 1 2.083 9H3.1z"/>'
            '</g>'
        )
    if kind == "camera":
        return (
            f'<g transform="translate({cx} {cy})" fill="none" stroke="{color}" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round">'
            f'<rect x="-21" y="-12" width="30" height="23" rx="6" fill="{color}" fill-opacity="0.12"/>'
            f'<path d="M9 -3 L22 -11 L22 5 Z" fill="{color}" fill-opacity="0.55" stroke="none"/>'
            f'<circle cx="-6" cy="-0.5" r="6.5" fill="{color}" fill-opacity="0.2"/>'
            '<path d="M-14 11 V17 H-2"/>'
            '</g>'
        )
    if kind == "desktop":
        return (
            f'<g transform="translate({cx} {cy})" fill="none" stroke="{color}" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round">'
            f'<rect x="-21" y="-16" width="42" height="27" rx="5" fill="{color}" fill-opacity="0.1"/>'
            '<path d="M-11 -6 H4 M-11 0 H11" stroke-opacity="0.65"/>'
            '<path d="M-5 11 V17 M-14 19 H14"/>'
            '</g>'
        )
    # send / telegram
    return (
        f'<g transform="translate({cx} {cy})" fill="{color}">'
        '<path d="M-22 -14 L22 0 L-22 14 L-15 0 Z" fill-opacity="0.88"/>'
        f'<path d="M-15 0 H22" fill="none" stroke="{t["card"]}" stroke-width="2.2" stroke-linecap="round" opacity="0.8"/>'
        '</g>'
    )


def project_svg(t: dict, project: dict, index: int) -> str:
    accent = t[project["accent"]]
    accent2 = t[project["accent2"]]
    p = project
    chip_svg = []
    cx = 140
    for item in p["chips"]:
        width = 28 + len(item) * 7.4
        chip_svg.append(
            f'<rect x="{cx:.1f}" y="126" width="{width:.1f}" height="28" rx="14" fill="{t["chip_fill"]}" stroke="{t["border"]}"/>'
            f'<text x="{cx + 12:.1f}" y="144.5" font-family="{SANS}" font-size="12" font-weight="600" fill="{t["muted"]}">{esc(item)}</text>'
        )
        cx += width + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="176" viewBox="0 0 1200 176" role="img" aria-label="{esc(p["title"])}">
<title>{esc(p["title"])} — {esc(p["label"])}</title>
<defs>
  <linearGradient id="cardbg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{t["card"]}"/>
    <stop offset="1" stop-color="{t["card2"]}"/>
  </linearGradient>
  <radialGradient id="cardglow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{accent}" stop-opacity="{t["glow1"]}"/>
    <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="cardline" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{accent}"/>
    <stop offset="1" stop-color="{accent2}"/>
  </linearGradient>
  <clipPath id="clip"><rect width="1200" height="176" rx="22"/></clipPath>
</defs>
<g clip-path="url(#clip)">
  <rect width="1200" height="176" fill="url(#cardbg)"/>
  <circle cx="80" cy="210" r="300" fill="url(#cardglow)"/>
  <rect x="0" y="0" width="6" height="176" fill="url(#cardline)" opacity="0.9"/>
</g>
<rect x="0.6" y="0.6" width="1198.8" height="174.8" rx="21.4" fill="none" stroke="{t["border"]}"/>

<rect x="38" y="40" width="76" height="76" rx="19" fill="{accent}" fill-opacity="0.1" stroke="{accent}" stroke-opacity="0.35"/>
{icon_markup(p["icon"], 76, 78, t, accent)}

<text x="140" y="40" font-family="{SANS}" font-size="11" font-weight="700" letter-spacing="2.2" fill="{accent}">{esc(p["label"])}</text>
<text x="140" y="76" font-family="{SANS}" font-size="28" font-weight="700" fill="{t["text"]}">{esc(p["title"])}</text>
<text x="140" y="106" font-family="{SANS}" font-size="16" fill="{t["muted"]}">{esc(p["desc"])}</text>
{''.join(chip_svg)}

<text x="1160" y="106" text-anchor="end" font-family="{SANS}" font-size="82" font-weight="800" fill="{accent}" opacity="{t["big_number_opacity"]}">{index:02d}</text>
<text x="1160" y="151" text-anchor="end" font-family="{SANS}" font-size="12" font-weight="600" fill="{accent}" opacity="0.95">открыть →</text>
</svg>
'''


def categories_from(languages: dict) -> list[tuple[str, int]]:
    totals: dict[str, int] = {}
    for lang, size in languages.items():
        cat = CATEGORY_MAP.get(lang, "Other")
        totals[cat] = totals.get(cat, 0) + int(size)
    ordered = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    # Keep the dashboard readable: at most six segments.
    if len(ordered) > 6:
        head = ordered[:5]
        rest = sum(size for _, size in ordered[5:])
        if rest:
            head.append(("Other", rest))
        ordered = head
    return [(name, size) for name, size in ordered if size > 0]


def stats_svg(t: dict, stats: dict) -> str:
    total = sum(stats["languages"].values()) or 1
    cats = categories_from(stats["languages"])
    tiles = [
        ("PUBLIC REPOS", str(stats["repos"]), t["a1"]),
        ("STARS", str(stats["stars"]), t["amber"]),
        ("FOLLOWERS", str(stats["followers"]), t["pink"]),
        ("GITHUB SINCE", str(stats["since"]), t["a3"]),
    ]
    tile_svg = []
    for i, (label, value, color) in enumerate(tiles):
        x = 44 + i * 280
        tile_svg.append(
            f'<rect x="{x}" y="66" width="264" height="82" rx="16" fill="{t["tile_fill"]}" stroke="{t["border"]}"/>'
            f'<circle cx="{x + 22}" cy="89" r="3.2" fill="{color}"/>'
            f'<text x="{x + 34}" y="93" font-family="{SANS}" font-size="11.5" font-weight="600" letter-spacing="1.2" fill="{t["muted"]}">{esc(label)}</text>'
            f'<text x="{x + 20}" y="130" font-family="{SANS}" font-size="33" font-weight="800" fill="{t["text"]}">{esc(value)}</text>'
        )

    bar_x, bar_y, bar_w, bar_h = 44, 192, 1112, 18
    segments = []
    cursor = bar_x
    for i, (name, size) in enumerate(cats):
        width = bar_w * size / total
        color = LANG_COLORS.get(name, LANG_COLORS["Other"])
        segments.append(f'<rect x="{cursor:.2f}" y="{bar_y}" width="{max(width, 0.8):.2f}" height="{bar_h}" fill="{color}"/>')
        cursor += width

    legend = []
    step = bar_w / max(len(cats), 1)
    for i, (name, size) in enumerate(cats):
        x = bar_x + i * step
        pct = round(100 * size / total)
        color = LANG_COLORS.get(name, LANG_COLORS["Other"])
        legend.append(
            f'<circle cx="{x + 4}" cy="228" r="4.2" fill="{color}"/>'
            f'<text x="{x + 16}" y="232.5" font-family="{SANS}" font-size="13.5" fill="{t["muted"]}">{esc(name)} {pct}%</text>'
        )

    try:
        display_date = date.fromisoformat(str(stats.get("date", ""))).strftime("%d.%m.%Y")
    except ValueError:
        display_date = str(stats.get("date", ""))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-label="GitHub stats">
<title>GitHub dashboard — {esc(stats["repos"])} repos, {esc(stats["stars"])} stars, {esc(stats["followers"])} followers</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{t["bg"]}"/>
    <stop offset="1" stop-color="{t["bg2"]}"/>
  </linearGradient>
  <radialGradient id="glow1" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{t["a1"]}" stop-opacity="{t["glow1"]}"/>
    <stop offset="1" stop-color="{t["a1"]}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glow2" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{t["a2"]}" stop-opacity="{t["glow2"]}"/>
    <stop offset="1" stop-color="{t["a2"]}" stop-opacity="0"/>
  </radialGradient>
  {theme_grid(t, 1200, 300)}
  <clipPath id="clip"><rect width="1200" height="300" rx="26"/></clipPath>
  <clipPath id="barclip"><rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="9"/></clipPath>
</defs>
<g clip-path="url(#clip)">
  <rect width="1200" height="300" fill="url(#bg)"/>
  <rect width="1200" height="300" fill="url(#grid)" opacity="{t["grid_opacity"]}"/>
  <circle cx="1120" cy="20" r="260" fill="url(#glow1)"/>
  <circle cx="860" cy="320" r="250" fill="url(#glow2)"/>
  <path d="M1120 26 H1150 V56" fill="none" stroke="{t["a1"]}" stroke-width="2" opacity="0.45"/>
</g>
<rect x="0.6" y="0.6" width="1198.8" height="298.8" rx="25.4" fill="none" stroke="{t["border"]}"/>

<text x="44" y="48" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="2.6" fill="{t["a1"]}">GITHUB // DASHBOARD</text>
<text x="1156" y="48" text-anchor="end" font-family="{SANS}" font-size="11" fill="{t["muted"]}">обновлено {esc(display_date)}</text>
{''.join(tile_svg)}

<text x="44" y="183" font-family="{SANS}" font-size="11.5" font-weight="600" letter-spacing="1.5" fill="{t["muted"]}">LANGUAGES</text>
<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="9" fill="{t["tile_fill"]}" stroke="{t["border"]}"/>
<g clip-path="url(#barclip)">{''.join(segments)}</g>
{''.join(legend)}
<text x="44" y="275" font-family="{SANS}" font-size="10.5" fill="{t["muted"]}" opacity="0.8">по байтам кода в публичных репозиториях</text>
</svg>
'''


def build(stats: dict, only: str | None = None) -> list[Path]:
    written: list[Path] = []
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "projects").mkdir(parents=True, exist_ok=True)

    if only != "stats":
        for theme_name, t in THEMES.items():
            path = ASSETS / f"hero-{theme_name}.svg"
            path.write_text(hero_svg(t), encoding="utf-8")
            written.append(path)
        for project in PROJECTS:
            for theme_name, t in THEMES.items():
                path = ASSETS / "projects" / f"{project['slug']}-{theme_name}.svg"
                path.write_text(project_svg(t, project, PROJECTS.index(project) + 1), encoding="utf-8")
                written.append(path)

    for theme_name, t in THEMES.items():
        path = ASSETS / f"stats-{theme_name}.svg"
        path.write_text(stats_svg(t, stats), encoding="utf-8")
        written.append(path)

    return written


def github_get(url: str, token: str | None) -> object:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "kurenieubivvaet-profile-builder",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def fetch_stats(user: str, token: str | None) -> dict:
    profile = github_get(f"https://api.github.com/users/{user}", token)
    repos = github_get(f"https://api.github.com/users/{user}/repos?per_page=100&type=owner&sort=updated", token)
    languages: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork") or repo.get("archived"):
            continue
        # The README repository itself would otherwise inflate the Python share
        # just because it contains this build script.
        if str(repo.get("name", "")).lower() == user.lower():
            continue
        data = github_get(repo["languages_url"], token)
        if isinstance(data, dict):
            for language, size in data.items():
                languages[language] = languages.get(language, 0) + int(size)
    return {
        "repos": profile["public_repos"],
        "stars": sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork")),
        "followers": profile["followers"],
        "since": int(str(profile["created_at"])[:4]),
        "date": date.today().isoformat(),
        "languages": dict(sorted(languages.items(), key=lambda kv: kv[1], reverse=True)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true", help="refresh stats from the GitHub API")
    parser.add_argument("--only", choices=["stats"], help="regenerate only the stats card")
    parser.add_argument("--user", default=os.environ.get("GITHUB_USER", DEFAULT_USER))
    args = parser.parse_args()

    if args.fetch:
        token = os.environ.get("GITHUB_TOKEN")
        stats = fetch_stats(args.user, token)
        STATS_FILE.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"refreshed stats for {args.user}: {stats['repos']} repos, {stats['stars']} stars")
    else:
        stats = json.loads(STATS_FILE.read_text(encoding="utf-8"))

    for path in build(stats, only=args.only):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
