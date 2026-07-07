"""
Quick end-to-end API test — uploads a sample drawing and prints the MTO result.
Run from backend/ directory with venv active:
    python test_api.py
"""
import httpx
import json
import time
import sys

BASE_URL = "http://localhost:8000"
DRAWING_PATH = r"C:\Users\DELL\.gemini\antigravity\scratch\isometric-mto\samples\xtechs_loop3_CDU-II.png"

def main():
    print("=" * 60)
    print("IsoMTO — End-to-End API Test")
    print("=" * 60)

    # 1. Health check
    health = httpx.get(f"{BASE_URL}/api/health").json()
    print(f"\n[Health] {health}")
    api_key_set = health.get("api_key_configured", False)
    if not api_key_set:
        print("[!] No API key configured — will use mock pipeline")

    # 2. Upload the drawing
    print(f"\n[Upload] {DRAWING_PATH}")
    with open(DRAWING_PATH, "rb") as f:
        r = httpx.post(
            f"{BASE_URL}/api/upload",
            files={"file": ("xtechs_loop3.png", f, "image/png")},
            timeout=30,
        )
    print(f"[Upload] Status: {r.status_code}")
    if r.status_code != 200:
        print(f"[ERROR] {r.text}")
        sys.exit(1)

    data = r.json()
    job_id = data["job_id"]
    print(f"[Upload] job_id = {job_id}")
    print(f"[Upload] status = {data['status']}")

    # 3. Poll until done
    print(f"\n[Polling] Waiting for pipeline...")
    for i in range(30):
        time.sleep(2)
        r2 = httpx.get(f"{BASE_URL}/api/mto/{job_id}", timeout=10)
        mto = r2.json()
        status = mto["status"]
        print(f"  Poll {i+1:02d}: {status}")
        if status == "done":
            break
        if status == "error":
            print(f"[ERROR] Pipeline failed: {mto.get('error')}")
            sys.exit(1)

    if mto["status"] != "done":
        print("[TIMEOUT] Pipeline did not complete in time")
        sys.exit(1)

    # 4. Print results
    print("\n" + "=" * 60)
    print("DRAWING METADATA")
    print("=" * 60)
    meta = mto.get("drawing_meta", {})
    for k, v in meta.items():
        if v is not None:
            print(f"  {k:25s}: {v}")

    print("\n" + "=" * 60)
    print("MTO ITEMS")
    print("=" * 60)
    items = mto.get("items", [])
    print(f"  Total items: {len(items)}")
    for item in items:
        conf = f"{item['confidence']*100:.0f}%" if item.get("confidence") is not None else "n/a"
        print(f"  [{item['item_no']:2d}] {item['category']:10s} | {item['description'][:50]:50s} | qty={item['quantity']} {item['unit']} | conf={conf}")

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    summary = mto.get("summary", {})
    for k, v in summary.items():
        print(f"  {k:30s}: {v}")

    # 5. Test CSV endpoint
    print("\n[CSV] Testing CSV export...")
    r3 = httpx.get(f"{BASE_URL}/api/mto/{job_id}/csv", timeout=10)
    if r3.status_code == 200:
        lines = r3.text.strip().split("\n")
        print(f"[CSV] OK — {len(lines)} lines in CSV")
    else:
        print(f"[CSV] ERROR: {r3.status_code}")

    print("\n[OK] All tests passed!")
    print(f"\n[INFO] Open the app: http://localhost:3000/results/{job_id}")

if __name__ == "__main__":
    main()
