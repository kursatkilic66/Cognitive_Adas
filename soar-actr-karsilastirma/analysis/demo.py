"""An animation of one model: an unpractised and a practised driver, same traffic.

Usage:  python -m analysis.demo intersection 2
        python -m analysis.demo intersection 2 --arch soar

The published animations use traffic 19 (highway), 2 (intersection) and 4 (roundabout).
"""

from __future__ import annotations

import argparse

from PIL import Image, ImageDraw, ImageFont

from analysis.plots import FIGURES, INK, MUTED
from env.agent_api import CYCLE_S, Agent, make_agent
from env.knowledge import CUES
from env.runner import EPISODES_PER_BLOCK, N_BLOCKS, SCENARIOS, run_episode
from env.scenarios import POLICY_FREQ

PRACTICE_SEEDS = range(100, 100 + N_BLOCKS * EPISODES_PER_BLOCK)  # not used for evaluation
PANEL_HEIGHT, WIDTH = 118, 480
BLUE, ORANGE = "#257de0", "#c2500f"


def font(size: int) -> ImageFont.FreeTypeFont:
    from matplotlib import font_manager

    return ImageFont.truetype(font_manager.findfont("DejaVu Sans"), size)


def explain(row: dict) -> tuple[str, str]:
    """Two lines about the last decision, in the terms of the architecture."""
    if row["impasse"] is None:  # ACT-R
        facts = row["retrieved"] or "no fact needed"
        time = f"thinking time {row['time_ms']} ms   facts: {facts}"
        return time, f"rules: {row['productions'][:68]}"
    time = f"thinking time {row['steps'] * CYCLE_S * 1000:.0f} ms ({row['steps']} cycles)"
    how = "tie impasse, substate" if row["impasse"] else "no impasse"
    facts = row["judged"] or "no fact needed"
    return f"{time}   facts: {facts}", f"{how}   chunks learned: {row['learned_total']}"


def film(agent: Agent, title: str, scenario: str, env_seed: int) -> tuple[list, str]:
    """Drive one episode and return one picture per step."""
    frames = []

    def on_step(env, view, decision, action, answer, rows):
        picture = Image.fromarray(env.render())
        picture = picture.resize((WIDTH, round(picture.height * WIDTH / picture.width)))
        frame = Image.new("RGB", (WIDTH, picture.height + PANEL_HEIGHT), "white")
        frame.paste(picture, (0, PANEL_HEIGHT))
        draw = ImageDraw.Draw(frame)
        draw.text((10, 6), title, fill=INK, font=font(15))
        cues = "   ".join(f"{name}: {view.cues[name]}" for name in list(CUES)[1:])
        draw.text((10, 30), cues, fill=MUTED, font=font(12))
        if answer is not None:
            text, color = "thinking ...", ORANGE
        else:
            text, color = f"decision: {decision}", BLUE
        draw.text((10, 50), text, fill=color, font=font(15))
        if rows:
            first, second = explain(rows[-1])
            draw.text((10, 76), first, fill=INK, font=font(11))
            draw.text((10, 94), second, fill=MUTED, font=font(11))
        frames.append(frame)

    _, episode = run_episode(agent, scenario, env_seed, "rgb_array", on_step)
    return frames, episode["outcome"]


def make(arch: str, scenario: str, env_seed: int) -> None:
    films = []
    for title, seeds in (("First drive", ()), ("After 50 practice drives", PRACTICE_SEEDS)):
        agent = make_agent(arch, "on", seed=0)
        try:
            for seed in seeds:
                run_episode(agent, scenario, seed)
                agent.rest(10)
            films.append(film(agent, title, scenario, env_seed))
        finally:
            agent.close()
    (first, outcome1), (second, outcome2) = films
    height = first[0].height
    pictures = []
    for index in range(max(len(first), len(second)) + 2 * POLICY_FREQ):
        both = Image.new("RGB", (2 * WIDTH + 10, height + 24), "white")
        for column, (frames, outcome) in enumerate(((first, outcome1), (second, outcome2))):
            left = column * (WIDTH + 10)
            both.paste(frames[min(index, len(frames) - 1)], (left, 0))
            if index >= len(frames):
                text = f"{outcome} after {len(frames) / POLICY_FREQ:.1f} s"
                ImageDraw.Draw(both).text((left + 10, height + 3), text, fill=INK, font=font(14))
        pictures.append(
            both.quantize(128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        )
    FIGURES.mkdir(parents=True, exist_ok=True)
    name = f"demo_{scenario}" if arch == "actr" else f"demo_{arch}_{scenario}"
    path = FIGURES / f"{name}.gif"
    pictures[0].save(
        path, save_all=True, append_images=pictures[1:], duration=1000 // POLICY_FREQ, loop=0
    )
    print(f"{path.name}: seed {env_seed}, first drive {outcome1}, after practice {outcome2}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument("env_seed", type=int)
    parser.add_argument("--arch", choices=("actr", "soar"), default="actr")
    args = parser.parse_args()
    make(args.arch, args.scenario, args.env_seed)


if __name__ == "__main__":
    main()
