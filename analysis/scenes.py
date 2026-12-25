"""One moment of each scenario, with the cues that the models receive.

Usage:  python -m analysis.scenes
"""

from __future__ import annotations

from agents.reference_agent import ReferenceAgent
from analysis.plots import INK, plt, save
from env.runner import run_episode

# scenario: (traffic seed, step). Seeds 0-99 are not used for evaluation.
SCENES = {"highway": (10, 11), "intersection": (20, 4), "roundabout": (0, 6)}


def moment(scenario: str) -> tuple:
    """The picture of the scene and its cues."""
    seed, wanted = SCENES[scenario]
    step, found = 0, None

    def on_step(env, view, decision, action, answer, rows):
        nonlocal step, found
        if step == wanted:
            config = env.unwrapped.config  # draw this one picture at twice the usual size
            for key in ("screen_width", "screen_height", "scaling"):
                config[key] = config[key] * 2
            found = env.render(), view.cues, decision
        step += 1

    run_episode(ReferenceAgent(), scenario, seed, "rgb_array", on_step)
    return found


def main() -> None:
    figure = plt.figure(figsize=(5.8, 4.8), layout="constrained")
    axes = figure.subplot_mosaic(
        [["highway", "highway"], ["intersection", "roundabout"]], height_ratios=[0.26, 1]
    )
    figure.get_layout_engine().set(hspace=0.12)
    for scenario, axis in axes.items():
        picture, cues, decision = moment(scenario)
        if scenario == "highway":  # only the part with the road
            quarter = len(picture) // 4
            picture = picture[quarter:-quarter]
        axis.imshow(picture)
        axis.axis("off")
        axis.set_title(scenario.capitalize(), loc="left", weight="bold", fontsize=10)
        beside = "next lane" if cues["stream"] == "lane" else "crossing"
        gaps = f"ahead: {cues['ahead']}, {beside}: {cues['side']}"
        text = f"{gaps}\nspeed: {cues['speed']}  →  {decision}"
        axis.text(0, -0.03, text, transform=axis.transAxes, va="top", fontsize=9, color=INK)
        print(scenario, cues, decision)
    save(figure, "fig0_scenarios")


if __name__ == "__main__":
    main()
