import http.server
import json
import threading
import urllib.request

# Documented assumption: Since no fixed student-scores endpoint was provided,
# this script runs a lightweight local JSON API server to simulate the external
# REST call cleanly without third-party dependencies.
SAMPLE_SCORES = [
    {"student": "Aarav", "score": 84},
    {"student": "Divya", "score": 91},
    {"student": "Karthik", "score": 76},
    {"student": "Meera", "score": 88},
    {"student": "Rohan", "score": 69},
    {"student": "Sneha", "score": 95},
    {"student": "Vikram", "score": 81},
]


class _ScoreAPIHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/scores":
            body = json.dumps({"scores": SAMPLE_SCORES}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def fetch_scores_from_api(api_url: str) -> list[dict]:
    with urllib.request.urlopen(api_url, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["scores"]


def print_terminal_chart(records: list[dict], avg_score: float) -> None:
    print(f"\nStudent Test Scores (Class Average: {avg_score:.2f})\n")
    for r in records:
        bar = "#" * (r["score"] // 3)
        marker = " (>= avg)" if r["score"] >= avg_score else ""
        print(f"{r['student']:<10} | {bar:<34} {r['score']}{marker}")


def save_svg_chart(records: list[dict], avg_score: float, out_path: str) -> None:
    width, height = 680, 380
    pad_left, pad_bottom, chart_h, chart_w = 60, 50, 250, 580
    bar_step = chart_w / len(records)
    bar_w = bar_step * 0.58

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'style="font-family: Arial, sans-serif; background: #ffffff;">',
        f'<text x="{width // 2}" y="30" text-anchor="middle" font-size="16" font-weight="bold" fill="#0f172a">'
        f'Student Test Scores vs. Class Average ({avg_score:.2f})</text>',
        f'<line x1="{pad_left}" y1="{height - pad_bottom}" x2="{pad_left + chart_w}" '
        f'y2="{height - pad_bottom}" stroke="#334155" stroke-width="1.5"/>',
    ]

    for idx, r in enumerate(records):
        bh = (r["score"] / 100.0) * chart_h
        x = pad_left + idx * bar_step + (bar_step - bar_w) / 2
        y = (height - pad_bottom) - bh
        color = "#1e3a5f" if r["score"] >= avg_score else "#64748b"
        lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{color}" rx="3"/>')
        lines.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
            f'font-size="12" font-weight="bold" fill="#0f172a">{r["score"]}</text>'
        )
        lines.append(
            f'<text x="{x + bar_w / 2:.1f}" y="{height - pad_bottom + 20}" text-anchor="middle" '
            f'font-size="12" fill="#334155">{r["student"]}</text>'
        )

    avg_y = (height - pad_bottom) - (avg_score / 100.0) * chart_h
    lines.append(
        f'<line x1="{pad_left}" y1="{avg_y:.1f}" x2="{pad_left + chart_w}" y2="{avg_y:.1f}" '
        f'stroke="#d97706" stroke-width="2" stroke-dasharray="6,4"/>'
    )
    lines.append(
        f'<text x="{pad_left + chart_w - 4}" y="{avg_y - 6:.1f}" text-anchor="end" '
        f'font-size="11" font-weight="bold" fill="#d97706">Avg: {avg_score:.2f}</text>'
    )
    lines.append("</svg>")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    server = http.server.HTTPServer(("127.0.0.1", 0), _ScoreAPIHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        records = fetch_scores_from_api(f"http://127.0.0.1:{port}/api/scores")
    finally:
        server.shutdown()

    avg_score = sum(r["score"] for r in records) / len(records)
    print(f"Fetched {len(records)} student records. Average score: {avg_score:.2f}")
    print_terminal_chart(records, avg_score)

    out_chart = "student_scores_chart.svg"
    save_svg_chart(records, avg_score, out_chart)
    print(f"\nSaved bar chart to {out_chart} (open in browser to view)")


if __name__ == "__main__":
    main()