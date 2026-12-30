"""Gemini API free-tier brain backend for AgentForge/FlowForge.

Verified primary sources 2026-12-30 (see GOOGLE-STUDIO-VERTEX-2026-12-30.md):
- AI Studio / Gemini API Free tier: $0, no card, active project (some need
  verification), free input/output tokens on select models (e.g. Gemini
  Helium/Hydrogen Standard free of charge), per-project RPM/TPM/RPD,
  RPD resets midnight Pacific, exact limits in AI Studio rate-limit page.
- VIDEO IS NOT FREE: Gemini Omni Flash free = Not supported; Veo/Omni
  video = paid tier only. This adapter REFUSES video generation.
- Vertex AI / Agent Builder: billing enabled required; Cloud Free Trial
  needs credit card/payment method, $300/90d, and credit can't pay for
  Gemini platform (Vertex) for signups on/after 2026-11-16. HOLD.
- Terms: 18+, professional/business, EEA/CH/UK API clients paid only,
  free-tier content used to improve Google products + human review,
  no sensitive/confidential/personal data, no competing-model dev,
  no reverse engineering. Google claims no ownership of generated content.
Forge-only: our AgentForge agent, Google = brain substrate only.
Key via Secure Vault env injection only (GEMINI_API_KEY), never chat/code.
1 account/project only, no quota farming/rotation.
"""
import json, os, urllib.request, urllib.error

FREE_MODELS = ("gemini-helium", "gemini-4-hydrogen", "gemini-3.8-flash",
               "gemini-3.5-flash-lite")
VIDEO_MODELS = ("veo", "gemini-omni", "genie")
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent"

class Hold(RuntimeError): pass

def preflight(model="gemini-helium", kind="text"):
    if kind == "video" or any(v in model for v in VIDEO_MODELS):
        raise Hold("HOLD video: Gemini Omni/Veo free tier Not supported, "
                   "paid tier only; owner said no paid. Use Kaggle FlowForge.")
    if model not in FREE_MODELS:
        raise Hold(f"HOLD model {model!r} not in verified free list {FREE_MODELS}")
    if not os.environ.get("GEMINI_API_KEY"):
        raise Hold("HOLD no GEMINI_API_KEY in env (Secure Vault / Actions secret, 1 account, no billing)")
    return dict(ok=True, model=model, kind=kind, cost_usd=0, card=False)

def generate(prompt, model="gemini-helium", kind="text", timeout=60):
    """Agent-brain text call. Fail-closed; 403 free-tier-unavailable and
    429 quota surface as HOLD, never retry on another account/key."""
    preflight(model, kind)
    if not prompt or len(prompt) > 200_000:
        raise Hold("HOLD prompt empty/oversize")
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(ENDPOINT.format(m=model), data=body,
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        raise Hold(f"HOLD Gemini HTTP {e.code} (403=free tier unavailable/"
                   f"verification, 429=quota; do not rotate accounts)") from None
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        raise Hold("HOLD malformed Gemini response") from None

PROOF_PLAN_9 = [
 dict(n=i+1, type=t, brain="gemini-free script/prompt/QC text only",
      render="kaggle-flowforge LTX/Wan smallest grade", judge="3-judge >90")
 for i, t in enumerate(["acting-silent"]*3 + ["dialogue-lipsync"]*3 +
                       ["wide-cinematic"]*3)]
