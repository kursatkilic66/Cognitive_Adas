import gymnasium as gym
import highway_env

env = gym.make("highway-v0", render_mode="human")
env.unwrapped.configure({
    "observation": {"type": "Kinematics", "vehicles_count": 5,
                    "features": ["presence", "x", "y", "vx", "vy"],
                    "normalize": False, "absolute": False},
    "action": {"type": "DiscreteMetaAction"},
    "lanes_count": 3, "duration": 40,
})
obs, info = env.reset()
done = truncated = False
while not (done or truncated):
    action = env.action_space.sample()
    obs, reward, done, truncated, info = env.step(action)
    print(obs[0], info["crashed"])
env.close()