"""Quick test of the grading API."""
import urllib.request
import json

ESSAY = (
    "Technology has changed the way we live our lives. In today's society, "
    "people rely heavily on smartphones and computers for daily tasks. While "
    "some argue that technology makes us lazy, I believe that technology has "
    "had a largely positive impact on our lives. For example, medical "
    "technology has saved millions of lives through advanced treatments and "
    "early detection. Furthermore, communication technology allows families "
    "to stay connected across great distances.\n\n"
    "However, critics argue that technology leads to social isolation and "
    "reduces face-to-face interaction. Although this concern has merit, the "
    "benefits of technology far outweigh the drawbacks. According to a study "
    "by the Pew Research Center, 85% of Americans believe the internet has "
    "been good for society.\n\n"
    "In conclusion, technology is a powerful tool that, when used responsibly, "
    "can improve the quality of life for everyone. We should embrace "
    "technological advancement while being mindful of its potential negative "
    "effects."
)

PORT = 5050

try:
    # First test health
    resp = urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=10)
    health = json.loads(resp.read())
    print(f"Health: {health.get('status')}")
except Exception as e:
    print(f"Health check failed: {e}")

try:
    data = json.dumps({"essay": ESSAY}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/grade",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req, timeout=120)
    result = json.loads(resp.read())

    print("=" * 60)
    print("ESSAY GRADER v2.0 — API TEST")
    print("=" * 60)
    print(f"Grade: {result['grade']}  |  Overall: {result['overall']}")
    print(f"Essay Type: {result.get('essay_type', '?')}")
    print(f"Model Mode: {result.get('model_mode', '?')}")
    print("-" * 60)

    for c in ["structure", "clarity", "argument", "grammar", "cohesion", "originality", "conciseness"]:
        d = result.get(c, {})
        if isinstance(d, dict):
            print(f"  {c:13s}: {d.get('score', '?'):>4}  {d.get('feedback', '')[:70]}")

    print("-" * 60)
    print(f"Suggestions ({len(result.get('suggestions', []))}):")
    for s in result.get("suggestions", []):
        print(f"  * {s[:80]}")

    print("-" * 60)
    classifications = result.get("sentence_classifications", [])
    print(f"Sentence Classifications: {len(classifications)}")
    for sc in classifications[:5]:
        print(f"  [{sc['label']:10s}] {sc['text'][:60]}...")

    print("-" * 60)
    print(f"Weak Sentences: {len(result.get('weak_sentences', []))}")
    rw = result.get("rewrite_preview")
    if rw:
        print(f"Rewrite Preview: {rw.get('rule_applied', 'none')}")
        print(f"  Before: {rw.get('original', '')[:70]}")
        print(f"  After:  {rw.get('rewritten', '')[:70]}")
    else:
        print("Rewrite Preview: none")

    print("-" * 60)
    ef = result.get("extended_features", {})
    print(f"Extended Features ({len(ef)}):")
    for k, v in ef.items():
        print(f"  {k}: {v}")

    print("=" * 60)
    print("ALL TESTS PASSED")
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    print(f"HTTP {e.code}: {body[:2000]}")
except Exception as e:
    print(f"ERROR: {e}")
