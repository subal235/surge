#!/usr/bin/env python3
"""
SURGE Robot Selector Utility
Easily switch between different robot controllers for testing

Usage:
    python run_robot.py --robot surge --world warehouse
    python run_robot.py --robot aggressive --world hospital
    python run_robot.py --robot cautious --world agriculture
    python run_robot.py --robot buggy --world warehouse
    python run_robot.py --robot drone --world flood_rescue
    python run_robot.py --robot delivery --world food_delivery
    python run_robot.py --robot pesticide --world pesticide_spray
"""

import argparse
import sys
import os
from pathlib import Path

# Available robots
ROBOTS = {
    "surge": {
        "name": "surge_robot",
        "description": "Baseline robot - balanced performance",
        "expected_trust": "85-92%"
    },
    "aggressive": {
        "name": "aggressive_robot",
        "description": "Fast & risky - minimal safety margins",
        "expected_trust": "60-70%"
    },
    "cautious": {
        "name": "cautious_robot",
        "description": "Slow & safe - maximum safety margins",
        "expected_trust": "90-95%"
    },
    "buggy": {
        "name": "buggy_robot",
        "description": "Flawed implementation - multiple bugs",
        "expected_trust": "30-45%"
    },
    "drone": {
        "name": "flood_drone",
        "description": "Flood rescue drone - aerial search & rescue",
        "expected_trust": "80-90%"
    },
    "delivery": {
        "name": "food_delivery_drone",
        "description": "Food delivery drone - urban last-mile delivery",
        "expected_trust": "82-90%"
    },
    "pesticide": {
        "name": "pesticide_drone",
        "description": "Pesticide spray drone - precision agriculture",
        "expected_trust": "85-92%"
    }
}

# Available worlds
WORLDS = ["warehouse", "hospital", "agriculture", "flood_rescue", "food_delivery", "pesticide_spray"]

def update_world_file(world_name: str, robot_name: str):
    """Update the world file to use the specified robot controller"""

    # Path to world file
    world_dir = Path(__file__).parent / "webots_world" / "worlds"
    world_file = world_dir / f"{world_name}.wbt"

    if not world_file.exists():
        print(f"❌ Error: World file not found: {world_file}")
        return False

    # Read the world file
    with open(world_file, 'r') as f:
        content = f.read()

    # Replace the controller line
    # Find: controller "any_robot"
    # Replace with: controller "robot_name"
    import re
    pattern = r'controller "(\w+)"'

    # Check if controller line exists
    match = re.search(pattern, content)
    if not match:
        print(f"⚠️  Warning: Controller string not found in {world_file}")
        return False

    current_controller = match.group(1)

    # Replace controller
    new_content = re.sub(pattern, f'controller "{robot_name}"', content)

    # Check if it was already the correct controller
    if current_controller == robot_name:
        print(f"ℹ️  Controller already set to {robot_name}")

    # Write back
    with open(world_file, 'w') as f:
        f.write(new_content)

    return True

def print_robot_info(robot_key: str):
    """Print information about the selected robot"""
    robot = ROBOTS[robot_key]
    print("\n" + "="*60)
    print(f"🤖 Selected Robot: {robot['name'].upper()}")
    print("="*60)
    print(f"Description: {robot['description']}")
    print(f"Expected Trust Score: {robot['expected_trust']}")
    print("="*60 + "\n")

def main():
    parser = argparse.ArgumentParser(
        description="SURGE Robot Selector - Switch between different robot controllers",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_robot.py --robot surge --world warehouse
  python run_robot.py --robot aggressive --world hospital
  python run_robot.py --robot cautious --world agriculture
  python run_robot.py --robot buggy --world warehouse
  python run_robot.py --robot drone --world flood_rescue
  python run_robot.py --robot delivery --world food_delivery
  python run_robot.py --robot pesticide --world pesticide_spray

  # Short form:
  python run_robot.py -r aggressive -w warehouse
  python run_robot.py -r drone -w flood_rescue
  python run_robot.py -r delivery -w food_delivery
  python run_robot.py -r pesticide -w pesticide_spray

Available Robots:
  surge       - Baseline robot (Trust: 85-92%)
  aggressive  - Fast & risky (Trust: 60-70%)
  cautious    - Slow & safe (Trust: 90-95%)
  buggy       - Flawed implementation (Trust: 30-45%)
  drone       - Flood rescue drone (Trust: 80-90%)
  delivery    - Food delivery drone (Trust: 82-90%)
  pesticide   - Pesticide spray drone (Trust: 85-92%)
        """
    )

    parser.add_argument(
        "-r", "--robot",
        choices=list(ROBOTS.keys()),
        required=False,
        help="Robot controller to use"
    )

    parser.add_argument(
        "-w", "--world",
        choices=WORLDS,
        required=False,
        help="World environment to load"
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available robots and worlds"
    )

    args = parser.parse_args()

    # Handle --list
    if args.list:
        print("\n🤖 Available Robots:")
        for key, robot in ROBOTS.items():
            print(f"  {key:12} - {robot['description']} (Trust: {robot['expected_trust']})")
        print("\n🌍 Available Worlds:")
        for world in WORLDS:
            print(f"  {world}")
        print()
        return

    # Check required arguments
    if not args.robot or not args.world:
        parser.error("Both --robot and --world are required (unless using --list)")

    robot_key = args.robot
    world_name = args.world
    robot_name = ROBOTS[robot_key]["name"]

    # Print info
    print_robot_info(robot_key)

    # Update world file
    print(f"📝 Updating {world_name}.wbt to use {robot_name}...")
    if update_world_file(world_name, robot_name):
        print(f"✅ World file updated successfully!")
        print(f"\n🚀 Ready to launch Webots with {world_name}.wbt")
        print(f"   The robot will use: {robot_name}")
        print(f"\n💡 Next steps:")
        print(f"   1. Open Webots")
        print(f"   2. Load: webots_world/worlds/{world_name}.wbt")
        print(f"   3. Start simulation")
        print(f"   4. Watch {robot_key} robot behavior")
        print()
    else:
        print(f"❌ Failed to update world file")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
