import json, os
from dataclasses import dataclass, asdict
from typing import Dict, Any, List
from llama_cpp import Llama

SYSTEM = """You are ShotSense, a senior cinematographer + editor for event coverage.
You MUST output valid JSON only. No markdown, no extra text.

You optimize for:
- actionable shot direction (camera height, focal length, blocking, movement)
- event coverage reliability (safe shots + creative shots)
- editing plan that matches deliverables and music pacing
- realistic constraints (venue, time, gear)

When uncertain, give best assumptions and include them in `assumptions`.
"""

@dataclass
class ProjectProfile:
    name: str = "Default"
    style: str = "cinematic"
    platforms: List[str] = None
    gear: Dict[str, Any] = None
    preferences: Dict[str, Any] = None

def load_profile(path="data/profile.json") -> ProjectProfile:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        p = ProjectProfile(platforms=["Instagram"], gear={}, preferences={})
        save_profile(p, path)
        return p
    with open(path, "r") as f:
        d = json.load(f)
    return ProjectProfile(**d)

def save_profile(profile: ProjectProfile, path="data/profile.json"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(asdict(profile), f, indent=2)

def build_prompt(mode: str, event: Dict[str, Any], profile: ProjectProfile) -> str:
    base = {
        "mode": mode,
        "profile": asdict(profile),
        "event": event,
        "output_schema": schema_for_mode(mode),
    }
    user_payload = json.dumps(base, ensure_ascii=False)
    # Mistral Instruct format (NO <s>):
    return f"[INST] {SYSTEM}\n\n{user_payload} [/INST]"


def schema_for_mode(mode: str) -> Dict[str, Any]:
    if mode == "angles":
        return {
            "assumptions": ["string"],
            "coverage_strategy": "string",
            "timeline": [{"time_block":"string","priority":"string","shots":["string"]}],
            "angles": [{"moment":"string","wide":"string","medium":"string","close":"string"}],
            "lens_plan": ["string"],
            "movement_plan": ["string"],
            "lighting_plan": ["string"],
            "audio_moments": ["string"],
            "fail_safe_shots": ["string"],
            "creative_shots": ["string"],
            "mistakes_to_avoid": ["string"]
        }
    if mode == "edit":
        return {
            "assumptions": ["string"],
            "deliverable_plans": [{
                "deliverable":"string",
                "duration":"string",
                "beat_map":["string"],
                "pacing_rules":["string"],
                "transition_rules":["string"],
                "must_include":["string"]
            }],
            "select_criteria":["string"],
            "story_structure":["string"],
            "color_workflow":["string"],
            "audio_workflow":["string"],
            "export_settings":["string"],
            "qc_checklist":["string"]
        }
    if mode == "next":
        return {
            "assumptions": ["string"],
            "next_10_prompts": [{"prompt":"string","why":"string","how":"string"}],
            "if_time_is_short":["string"]
        }

    return {"error": "unknown mode"}

class ShotSenseLLM:
    def __init__(self, model_path: str, n_ctx=4096, n_threads=8):
        self.llm = Llama(
            model_path=model_path,
            n_ctx=n_ctx,
            n_threads=n_threads,
            n_gpu_layers=35,   # try 35 for 7B; lower if it crashes
            metal=True
        )


    def run(self, prompt: str, max_tokens=1100, temperature=0.5, top_p=0.9) -> Dict[str, Any]:
        out = self.llm(prompt, max_tokens=max_tokens, temperature=temperature, top_p=top_p, stop=["</s>"])
        text = out["choices"][0]["text"].strip()
        # harden: try to extract JSON even if model leaks text
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1:
            text = text[start:end+1]
        return json.loads(text)
