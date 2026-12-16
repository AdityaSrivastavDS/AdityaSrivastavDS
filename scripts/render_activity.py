#!/usr/bin/env python3
"""Render an honest public GitHub contribution calendar. No personal access token."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import argparse
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = {}
        self.tips = {}
        self.tip = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and {"data-date", "data-level", "id"} <= a.keys():
            self.cells[a["id"]] = (date.fromisoformat(a["data-date"]), int(a["data-level"]))
        if tag == "tool-tip" and a.get("for"):
            self.tip = a["for"]
            self.tips[self.tip] = ""
    def handle_data(self, data):
        if self.tip:
            self.tips[self.tip] += data
    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None

def parse(html):
    p = Calendar()
    p.feed(html)
    result = {}
    for key, (day, level) in p.cells.items():
        tip = p.tips.get(key, "").strip()
        match = re.match(r"([\d,]+) contributions?\b", tip, re.I)
        if match:
            count = int(match.group(1).replace(",", ""))
        elif re.match(r"No contributions?\b", tip, re.I):
            count = 0
        else:
            raise ValueError(f"Missing or unrecognized contribution tooltip for {day}")
        if not 0 <= level <= 4 or bool(count) != bool(level):
            raise ValueError(f"Invalid calendar values for {day}")
        result[day] = (level, count)
    days = sorted(result)
    if not 350 <= len(days) <= 380 or any(b - a != timedelta(days=1) for a,b in zip(days,days[1:])):
        raise ValueError(f"Unexpected calendar coverage: {len(days)} days")
    if abs((date.today() - days[-1]).days) > 2:
        raise ValueError("Calendar data is stale")
    return result

def render(days):
    dates = sorted(days)
    start = dates[0]
    end = dates[-1]
    offset = (start.weekday() + 1) % 7
    colors = ["#28242D", "#7D4059", "#B95F7B", "#E88CA7", "#D4AF37"]
    total = sum(count for level,count in days.values())
    active = sum(count > 0 for level,count in days.values())
    cols = (offset + len(dates) + 6) // 7
    step = 824 / cols
    cell = step - 3
    cells = []
    month_labels = []
    month_seen = None
    prev_x = -100
    for i, d in enumerate(dates):
        idx = i + offset
        x = 88 + (idx // 7) * step
        y = 129 + (idx % 7) * 16
        level, count = days[d]
        if d.month != month_seen and x-prev_x >= 45:
            month_labels.append(f'<text x="{x:.1f}" y="118" fill="#C5C0C3" font-size="13">{d:%b}</text>')
            month_seen, prev_x = d.month,x
        cells.append(f'<rect x="{x:.1f}" y="{y}" width="{cell:.1f}" height="13" rx="3" fill="{colors[level]}"><title>{d}: {count} contributions</title></rect>')
    legend = "".join(f'<rect x="{805+i*18}" y="268" width="13" height="13" rx="3" fill="{c}"/>' for i,c in enumerate(colors))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 305" width="960" height="305" role="img" aria-labelledby="title desc">
<title id="title">GitHub contribution activity</title><desc id="desc">{total} contributions across {active} active days, {start} to {end}, from the public GitHub calendar.</desc>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#101014"/><stop offset=".7" stop-color="#211B24"/><stop offset="1" stop-color="#151419"/></linearGradient><linearGradient id="scan"><stop stop-color="#F8F6F0" stop-opacity="0"/><stop offset=".5" stop-color="#F8F6F0" stop-opacity=".15"/><stop offset="1" stop-color="#F8F6F0" stop-opacity="0"/></linearGradient><clipPath id="graph"><rect x="88" y="129" width="824" height="109" rx="4"/></clipPath><style>.scan{{animation:scan 12s linear infinite}}@keyframes scan{{from{{transform:translateX(-110px)}}to{{transform:translateX(925px)}}}}@media(prefers-reduced-motion:reduce){{.scan{{display:none}}}}</style></defs>
<rect x="1" y="1" width="958" height="303" rx="22" fill="url(#bg)" stroke="#E88CA7" stroke-opacity=".3"/>
<g font-family="Inter,Segoe UI,Arial,sans-serif">
<text x="32" y="35" font-size="14" font-weight="700" letter-spacing="2" fill="#D4AF37">PUBLIC CONTRIBUTION CALENDAR</text>
<text x="32" y="80" font-size="38" font-weight="700" fill="#F8F6F0">{total:,}</text><text x="124" y="79" font-size="17" fill="#C5C0C3">contributions</text>
<text x="370" y="80" font-size="38" font-weight="700" fill="#E88CA7">{active}</text><text x="432" y="79" font-size="17" fill="#C5C0C3">active days</text>
<text x="928" y="78" text-anchor="end" font-size="14" fill="#C5C0C3">Through {end:%d %b %Y}</text>
<path d="M32 96H928" stroke="#E88CA7" stroke-opacity=".2"/>
{"".join(month_labels)}
<text x="45" y="156" font-size="12" fill="#C5C0C3">Mon</text><text x="45" y="188" font-size="12" fill="#C5C0C3">Wed</text><text x="45" y="220" font-size="12" fill="#C5C0C3">Fri</text>
{"".join(cells)}
<g clip-path="url(#graph)"><rect x="0" y="129" width="90" height="109" fill="url(#scan)" class="scan" opacity=".6"/></g>
<text x="32" y="279" font-size="13" fill="#C5C0C3">Source: public GitHub profile calendar · not a skill score</text><text x="798" y="279" text-anchor="end" font-size="12" fill="#C5C0C3">Less</text>{legend}<text x="898" y="279" font-size="12" fill="#C5C0C3">More</text>
</g></svg>'''
    ET.fromstring(svg)
    return svg + "\n"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("username")
    parser.add_argument("output", type=Path)
    parser.add_argument("--fixture", type=Path, help="Saved public calendar HTML for offline testing")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", args.username):
        parser.error("Invalid GitHub username")
    if args.fixture:
        html = args.fixture.read_text(encoding="utf-8")
    else:
        req = urllib.request.Request(f"https://github.com/users/{args.username}/contributions",headers={"User-Agent":"Mozilla/5.0","Accept-Language":"en-US"})
        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode("utf-8")
    result = render(parse(html))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temp = args.output.with_suffix(".tmp")
    temp.write_text(result, encoding="utf-8")
    temp.replace(args.output)
    print(f"Updated {args.output}")

if __name__ == "__main__":
    main()
