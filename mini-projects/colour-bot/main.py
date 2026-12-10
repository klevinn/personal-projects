
import cv2
import numpy as np
import mss
import time
import math
import threading

from collections import deque
from pynput import mouse, keyboard
from pynput.mouse import Controller


# ==========================================
# CONFIGURATION
# ==========================================

MIN_AREA = 100

# Tracking
MAX_TRACK_DISTANCE = 250
REACQUIRE_DISTANCE = 700
SMOOTHING = 0.55
PERSISTENCE_SECONDS = 1.0

# Cursor movement
CURSOR_MAX_SPEED = 1200
CURSOR_GAIN = 8.0
CURSOR_DEADZONE = 5

# Motion trail
TRAIL_LENGTH = 40

# Movement analysis
SPEED_SMOOTHING = 0.35
STATIONARY_THRESHOLD = 10
MAX_MOTION_INTERVAL = 0.25

# Predictive tracking
PREDICTION_HORIZON = 0.15
MAX_PREDICTION_DISTANCE = 120
PREDICTION_VISUAL_SCALE = 2.5  # Enlarges the preview offset only; does not change the actual estimate.

PREVIEW_NAME = "Colour Bot - Live Tracking"
PREVIEW_X = 20
PREVIEW_Y = 20
PREVIEW_WIDTH = 800
PREVIEW_HEIGHT = 450


# ==========================================
# COLOUR SELECTION
# ==========================================

def get_manual_colour():
    """Get RGB colour from terminal."""
    while True:
        try:
            value = input("Enter RGB (e.g. 255, 0, 0): ")
            rgb = tuple(int(x.strip()) for x in value.split(","))

            if len(rgb) != 3 or any(x < 0 or x > 255 for x in rgb):
                raise ValueError

            return rgb
        except ValueError:
            print("Invalid RGB. Try again.")


def pick_screen_colour(sct, monitor):
    """Sample a screen pixel after a mouse click."""
    print("\nColour picker activated!")
    print("Left-click a colour outside the preview window.")

    result = {}

    def on_click(x, y, button, pressed):
        if not pressed or button != mouse.Button.left:
            return

        if not (
            monitor["left"] <= x < monitor["left"] + monitor["width"]
            and monitor["top"] <= y < monitor["top"] + monitor["height"]
        ):
            return

        pixel = np.array(sct.grab({
            "left": x,
            "top": y,
            "width": 1,
            "height": 1
        }))

        result["rgb"] = (
            int(pixel[0, 0, 2]),
            int(pixel[0, 0, 1]),
            int(pixel[0, 0, 0])
        )

        print(f"Selected RGB: {result['rgb']}")
        return False

    listener = mouse.Listener(on_click=on_click)
    listener.start()
    listener.join()

    return result.get("rgb")


def rgb_to_hsv(rgb):
    """Convert RGB to OpenCV HSV."""
    pixel = np.uint8([[rgb]])
    hsv = cv2.cvtColor(pixel, cv2.COLOR_RGB2HSV)
    return hsv[0, 0]


# ==========================================
# COLOUR DETECTION
# ==========================================

def detect_colour(screenshot, target_hsv):
    """Detect pixels similar to the selected colour."""
    bgr = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    h, s, v = [int(x) for x in target_hsv]

    if s < 40:
        match = (
            (np.abs(hsv[:, :, 1].astype(int) - s) <= 40)
            &
            (np.abs(hsv[:, :, 2].astype(int) - v) <= 50)
        )
    else:
        hue_diff = np.abs(hsv[:, :, 0].astype(int) - h)
        hue_diff = np.minimum(hue_diff, 180 - hue_diff)

        match = (
            (hue_diff <= 10)
            &
            (np.abs(hsv[:, :, 1].astype(int) - s) <= 70)
            &
            (np.abs(hsv[:, :, 2].astype(int) - v) <= 70)
        )

    return match.astype(np.uint8) * 255


# ==========================================
# TARGET CANDIDATES
# ==========================================

def get_candidates(contours, monitor):
    """Extract valid colour regions."""
    candidates = []

    for contour in contours:
        area = cv2.contourArea(contour)

        if area < MIN_AREA:
            continue

        x, y, w, h = cv2.boundingRect(contour)
        center_x = x + w // 2 + monitor["left"]
        center_y = y + h // 2 + monitor["top"]

        candidates.append({
            "center": (center_x, center_y),
            "area": area,
            "box": (x, y, w, h)
        })

    return candidates


def find_target(candidates, previous_center, max_distance=MAX_TRACK_DISTANCE):
    """Find the largest initial target or nearest candidate within a distance limit."""
    if not candidates:
        return None

    if previous_center is None:
        return max(candidates, key=lambda item: item["area"])

    nearest = min(
        candidates,
        key=lambda item: (
            (item["center"][0] - previous_center[0]) ** 2
            + (item["center"][1] - previous_center[1]) ** 2
        )
    )

    distance_squared = (
        (nearest["center"][0] - previous_center[0]) ** 2
        + (nearest["center"][1] - previous_center[1]) ** 2
    )

    if distance_squared > max_distance ** 2:
        return None

    return nearest


# ==========================================
# CURSOR POSITION & DISTANCE
# ==========================================

def get_cursor_info(mouse_controller, target):
    cursor_x, cursor_y = mouse_controller.position

    if target is None:
        return {
            "cursor": (cursor_x, cursor_y),
            "target": None,
            "distance": None
        }

    dx = target[0] - cursor_x
    dy = target[1] - cursor_y
    distance = math.hypot(dx, dy)

    return {
        "cursor": (cursor_x, cursor_y),
        "target": target,
        "distance": distance,
        "direction": (dx, dy)
    }


# ==========================================
# TRACKING STATE
# ==========================================

def smooth_position(current, previous):
    if previous is None:
        return current

    alpha = SMOOTHING
    x = int(alpha * current[0] + (1 - alpha) * previous[0])
    y = int(alpha * current[1] + (1 - alpha) * previous[1])

    return (x, y)


# ==========================================
# CURSOR MOVEMENT
# ==========================================

def move_cursor_towards(mouse_controller, target, delta_time):
    """Move the cursor using time-based proportional movement."""
    cursor_x, cursor_y = mouse_controller.position

    dx = target[0] - cursor_x
    dy = target[1] - cursor_y
    distance = math.hypot(dx, dy)

    if distance <= CURSOR_DEADZONE:
        return

    speed = min(CURSOR_MAX_SPEED, distance * CURSOR_GAIN)
    step = min(distance, speed * delta_time)

    direction_x = dx / distance
    direction_y = dy / distance

    new_x = round(cursor_x + direction_x * step)
    new_y = round(cursor_y + direction_y * step)

    mouse_controller.position = (new_x, new_y)


# ==========================================
# MOTION ANALYSIS
# ==========================================

def get_direction(dx, dy):
    """Convert movement coordinates into a compass direction."""
    angle = math.degrees(math.atan2(dy, dx))

    directions = [
        "RIGHT",
        "DOWN-RIGHT",
        "DOWN",
        "DOWN-LEFT",
        "LEFT",
        "UP-LEFT",
        "UP",
        "UP-RIGHT"
    ]

    index = round(angle / 45) % 8
    return directions[index]


def calculate_motion(current, previous, delta_time, previous_speed):
    """Calculate target speed, direction and acceleration."""
    if previous is None or delta_time <= 0 or delta_time > MAX_MOTION_INTERVAL:
        return None, None, None, None

    dx = current[0] - previous[0]
    dy = current[1] - previous[1]

    distance = math.hypot(dx, dy)
    raw_speed = distance / delta_time

    if raw_speed < STATIONARY_THRESHOLD:
        direction = "STATIONARY"
    else:
        direction = get_direction(dx, dy)

    # Smooth speed to reduce measurement noise
    if previous_speed is None:
        speed = raw_speed
    else:
        speed = (
            SPEED_SMOOTHING * raw_speed
            + (1 - SPEED_SMOOTHING) * previous_speed
        )

    # Calculate acceleration from the change in smoothed speed
    if previous_speed is None:
        acceleration = None
    else:
        acceleration = (speed - previous_speed) / delta_time

    return speed, direction, acceleration, speed


def predict_position(current, previous, delta_time):
    """Estimate a short distance ahead using recent position and velocity."""
    if previous is None or delta_time <= 0 or delta_time > MAX_MOTION_INTERVAL:
        return None

    velocity_x = (current[0] - previous[0]) / delta_time
    velocity_y = (current[1] - previous[1]) / delta_time

    predicted_dx = velocity_x * PREDICTION_HORIZON
    predicted_dy = velocity_y * PREDICTION_HORIZON

    # Limit the prediction offset so noisy measurements cannot send it far away.
    prediction_distance = math.hypot(predicted_dx, predicted_dy)
    if prediction_distance > MAX_PREDICTION_DISTANCE:
        scale = MAX_PREDICTION_DISTANCE / prediction_distance
        predicted_dx *= scale
        predicted_dy *= scale

    return (
        round(current[0] + predicted_dx),
        round(current[1] + predicted_dy)
    )


# ==========================================
# MOTION TRAIL
# ==========================================

def draw_motion_trail(preview, trail, monitor):
    """Draw the target's recent movement history."""
    if len(trail) < 2:
        return

    points = [
        (
            point[0] - monitor["left"],
            point[1] - monitor["top"]
        )
        for point in trail
    ]

    total_segments = len(points) - 1

    for i in range(total_segments):
        brightness = int(50 + 205 * ((i + 1) / total_segments))
        trail_colour = (0, brightness, brightness)

        cv2.line(
            preview,
            points[i],
            points[i + 1],
            trail_colour,
            3,
            cv2.LINE_AA
        )

    cv2.circle(
        preview,
        points[-1],
        4,
        (0, 255, 255),
        -1
    )


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():
    pick_requested = threading.Event()
    mouse_controller = Controller()
    cursor_control = {"enabled": False}

    with mss.MSS() as sct:
        monitor = sct.monitors[1]

        print("\n========== COLOUR BOT ==========")
        print("1. Enter RGB manually")
        print("2. Pick colour from screen")

        choice = input("\nChoose method: ")

        if choice == "1":
            target_rgb = get_manual_colour()
        elif choice == "2":
            target_rgb = pick_screen_colour(sct, monitor)

            if target_rgb is None:
                print("No colour selected.")
                return
        else:
            print("Invalid selection.")
            return

        target_hsv = rgb_to_hsv(target_rgb)

        # Tracking variables
        previous_center = None
        last_seen_time = None
        target_area = 0
        trail = deque(maxlen=TRAIL_LENGTH)

        # Movement timing
        previous_move_time = time.monotonic()

        # Motion analysis variables
        motion_previous_center = None
        motion_previous_time = None
        previous_speed = None

        speed = None
        direction = None
        acceleration = None
        predicted_center = None

        # ======================================
        # KEYBOARD CONTROLS
        # ======================================

        def request_picker():
            pick_requested.set()

        def toggle_cursor_control():
            cursor_control["enabled"] = not cursor_control["enabled"]

            if cursor_control["enabled"]:
                print("\nCURSOR CONTROL ENABLED")
            else:
                print("\nCURSOR CONTROL DISABLED")

        def stop_cursor_control():
            cursor_control["enabled"] = False
            print("\nEMERGENCY STOP: Cursor control disabled.")

        hotkeys = keyboard.GlobalHotKeys({
            "<ctrl>+<alt>+c": request_picker,
            "<ctrl>+<alt>+m": toggle_cursor_control,
            "<ctrl>+<alt>+s": stop_cursor_control
        })

        hotkeys.start()

        # ======================================
        # CREATE PREVIEW
        # ======================================

        cv2.namedWindow(PREVIEW_NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(PREVIEW_NAME, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        cv2.moveWindow(PREVIEW_NAME, PREVIEW_X, PREVIEW_Y)

        mask_x1 = max(0, PREVIEW_X - monitor["left"] - 30)
        mask_y1 = max(0, PREVIEW_Y - monitor["top"] - 30)
        mask_x2 = min(monitor["width"], mask_x1 + 900)
        mask_y2 = min(monitor["height"], mask_y1 + 520)

        print("\n========== BOT STARTED ==========")
        print(f"Target RGB: {target_rgb}")
        print(f"Normal tracking distance: {MAX_TRACK_DISTANCE}px")
        print(f"Reacquisition distance: {REACQUIRE_DISTANCE}px")
        print("CTRL + ALT + C: Change colour")
        print("CTRL + ALT + M: Toggle cursor movement")
        print("CTRL + ALT + S: Emergency stop")
        print("Q: Quit")
        print("CTRL + C: Stop from terminal")
        print(f"Target persistence: {PERSISTENCE_SECONDS}s")
        print(f"Trail history: {TRAIL_LENGTH} positions")
        print("Cursor control starts DISABLED.")

        try:
            while True:
                current_time = time.monotonic()

                # ------------------------------
                # CHANGE TARGET COLOUR
                # ------------------------------

                if pick_requested.is_set():
                    pick_requested.clear()
                    cursor_control["enabled"] = False

                    new_rgb = pick_screen_colour(sct, monitor)

                    if new_rgb is not None:
                        target_rgb = new_rgb
                        target_hsv = rgb_to_hsv(target_rgb)

                        previous_center = None
                        last_seen_time = None
                        target_area = 0
                        trail.clear()

                        motion_previous_center = None
                        motion_previous_time = None
                        previous_speed = None

                        speed = None
                        direction = None
                        acceleration = None
                        predicted_center = None

                        print(f"\nNew target: {target_rgb}")

                    previous_move_time = time.monotonic()

                # ------------------------------
                # SCREEN CAPTURE
                # ------------------------------

                screenshot = np.array(sct.grab(monitor))

                # ------------------------------
                # COLOUR DETECTION
                # ------------------------------

                mask = detect_colour(screenshot, target_hsv)
                mask[mask_y1:mask_y2, mask_x1:mask_x2] = 0

                contours, _ = cv2.findContours(
                    mask,
                    cv2.RETR_EXTERNAL,
                    cv2.CHAIN_APPROX_SIMPLE
                )

                candidates = get_candidates(contours, monitor)

                # ------------------------------
                # TARGET TRACKING
                # ------------------------------

                target = find_target(
                    candidates,
                    previous_center,
                    MAX_TRACK_DISTANCE
                )

                reacquired = False

                if (
                    target is None
                    and previous_center is not None
                    and last_seen_time is not None
                    and current_time - last_seen_time <= PERSISTENCE_SECONDS
                ):
                    target = find_target(
                        candidates,
                        previous_center,
                        REACQUIRE_DISTANCE
                    )

                    if target is not None:
                        reacquired = True

                status = "SEARCHING"
                display_center = None

                if target is not None:
                    new_center = target["center"]

                    if reacquired:
                        previous_center = new_center
                        trail.clear()
                        status = "REACQUIRED"

                        # Reset motion calculations after reacquisition
                        motion_previous_center = None
                        motion_previous_time = None
                        previous_speed = None

                        speed = None
                        direction = None
                        acceleration = None
                        predicted_center = None
                    else:
                        previous_center = smooth_position(
                            new_center,
                            previous_center
                        )
                        status = "TRACKING"

                    last_seen_time = current_time
                    target_area = target["area"]
                    display_center = previous_center

                    trail.append(display_center)

                    # ------------------------------
                    # MOVEMENT ANALYSIS
                    # ------------------------------

                    if status == "TRACKING":
                        if motion_previous_center is not None:
                            motion_dt = current_time - motion_previous_time

                            speed, direction, acceleration, previous_speed = (
                                calculate_motion(
                                    display_center,
                                    motion_previous_center,
                                    motion_dt,
                                    previous_speed
                                )
                            )

                            predicted_center = predict_position(
                                display_center,
                                motion_previous_center,
                                motion_dt
                            )
                        else:
                            speed = None
                            direction = None
                            acceleration = None
                            previous_speed = None
                            predicted_center = None

                        motion_previous_center = display_center
                        motion_previous_time = current_time

                elif (
                    previous_center is not None
                    and last_seen_time is not None
                    and current_time - last_seen_time <= PERSISTENCE_SECONDS
                ):
                    display_center = previous_center
                    status = "TARGET LOST - REMEMBERING"

                    # Avoid calculating movement across a tracking gap
                    motion_previous_center = None
                    motion_previous_time = None
                    previous_speed = None

                    speed = None
                    direction = None
                    acceleration = None
                    predicted_center = None

                else:
                    previous_center = None
                    last_seen_time = None
                    target_area = 0
                    trail.clear()

                    motion_previous_center = None
                    motion_previous_time = None
                    previous_speed = None

                    speed = None
                    direction = None
                    acceleration = None
                    predicted_center = None

                    status = "SEARCHING"

                # ------------------------------
                # CURSOR MOVEMENT
                # ------------------------------

                if (
                    cursor_control["enabled"]
                    and status in ("TRACKING", "REACQUIRED")
                    and display_center is not None
                ):
                    movement_time = time.monotonic()
                    delta_time = movement_time - previous_move_time
                    delta_time = min(delta_time, 0.05)

                    move_cursor_towards(
                        mouse_controller,
                        display_center,
                        delta_time
                    )

                    previous_move_time = movement_time
                else:
                    previous_move_time = time.monotonic()

                # ------------------------------
                # CURSOR INFORMATION
                # ------------------------------

                cursor_info = get_cursor_info(
                    mouse_controller,
                    display_center
                )

                cursor_x, cursor_y = cursor_info["cursor"]
                distance = cursor_info["distance"]

                # ------------------------------
                # PREVIEW
                # ------------------------------

                preview = cv2.cvtColor(
                    screenshot,
                    cv2.COLOR_BGRA2BGR
                )

                local_cursor_x = cursor_x - monitor["left"]
                local_cursor_y = cursor_y - monitor["top"]

                draw_motion_trail(preview, trail, monitor)

                if (
                    0 <= local_cursor_x < monitor["width"]
                    and 0 <= local_cursor_y < monitor["height"]
                ):
                    cv2.circle(
                        preview,
                        (local_cursor_x, local_cursor_y),
                        8,
                        (255, 0, 0),
                        2
                    )

                if display_center is not None:
                    center_x, center_y = display_center
                    local_x = center_x - monitor["left"]
                    local_y = center_y - monitor["top"]

                    if status in ("TRACKING", "REACQUIRED"):
                        target_colour = (0, 255, 0)
                    else:
                        target_colour = (0, 165, 255)

                    cv2.circle(
                        preview,
                        (local_x, local_y),
                        12,
                        target_colour,
                        3
                    )

                    cv2.putText(
                        preview,
                        f"TARGET: ({center_x}, {center_y})",
                        (local_x + 15, local_y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        target_colour,
                        2
                    )

                    if (
                        0 <= local_cursor_x < monitor["width"]
                        and 0 <= local_cursor_y < monitor["height"]
                    ):
                        cv2.line(
                            preview,
                            (local_cursor_x, local_cursor_y),
                            (local_x, local_y),
                            (0, 255, 255),
                            2
                        )

                # Show an exaggerated visual offset for presentation.
                # The underlying prediction remains unchanged.
                if predicted_center is not None and display_center is not None:
                    prediction_dx = predicted_center[0] - display_center[0]
                    prediction_dy = predicted_center[1] - display_center[1]

                    predicted_x = round(
                        local_x + prediction_dx * PREDICTION_VISUAL_SCALE
                    )
                    predicted_y = round(
                        local_y + prediction_dy * PREDICTION_VISUAL_SCALE
                    )

                    if (
                        0 <= predicted_x < monitor["width"]
                        and 0 <= predicted_y < monitor["height"]
                    ):
                        cv2.line(
                            preview,
                            (local_x, local_y),
                            (predicted_x, predicted_y),
                            (255, 255, 0),
                            2
                        )
                        cv2.circle(
                            preview,
                            (predicted_x, predicted_y),
                            9,
                            (255, 255, 0),
                            2
                        )
                        cv2.drawMarker(
                            preview,
                            (predicted_x, predicted_y),
                            (255, 255, 0),
                            cv2.MARKER_CROSS,
                            18,
                            2
                        )
                        cv2.putText(
                            preview,
                            "PREDICTED",
                            (predicted_x + 12, predicted_y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (255, 255, 0),
                            2
                        )

                # ------------------------------
                # STATUS INFORMATION
                # ------------------------------

                movement_status = (
                    "ENABLED"
                    if cursor_control["enabled"]
                    else "DISABLED"
                )

                speed_text = (
                    f"SPEED: {speed:.1f} px/s"
                    if speed is not None
                    else "SPEED: N/A"
                )

                direction_text = (
                    f"DIRECTION: {direction}"
                    if direction is not None
                    else "DIRECTION: N/A"
                )

                acceleration_text = (
                    f"ACCELERATION: {acceleration:+.1f} px/s^2"
                    if acceleration is not None
                    else "ACCELERATION: N/A"
                )

                cv2.putText(
                    preview,
                    f"STATUS: {status}",
                    (20, monitor["height"] - 210),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    f"CURSOR CONTROL: {movement_status}",
                    (20, monitor["height"] - 180),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0) if cursor_control["enabled"] else (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    speed_text,
                    (20, monitor["height"] - 150),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    direction_text,
                    (20, monitor["height"] - 120),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    acceleration_text,
                    (20, monitor["height"] - 90),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    f"TRAIL POINTS: {len(trail)}",
                    (20, monitor["height"] - 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                distance_text = (
                    f"DISTANCE: {distance:.1f}px"
                    if distance is not None
                    else "DISTANCE: N/A"
                )

                cv2.putText(
                    preview,
                    distance_text,
                    (20, monitor["height"] - 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                # Mask preview region to prevent feedback
                preview[mask_y1:mask_y2, mask_x1:mask_x2] = (30, 30, 30)

                cv2.imshow(PREVIEW_NAME, preview)

                # ------------------------------
                # TERMINAL OUTPUT
                # ------------------------------

                speed_output = (
                    f"{speed:.1f}px/s"
                    if speed is not None
                    else "N/A"
                )

                acceleration_output = (
                    f"{acceleration:+.1f}px/s^2"
                    if acceleration is not None
                    else "N/A"
                )

                print(
                    f"\rStatus: {status} "
                    f"| Speed: {speed_output} "
                    f"| Direction: {direction or 'N/A'} "
                    f"| Acceleration: {acceleration_output}       ",
                    end="",
                    flush=True
                )

                # ------------------------------
                # KEYBOARD CONTROLS
                # ------------------------------

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):
                    break

                time.sleep(0.01)

        except KeyboardInterrupt:
            print("\nStopping Colour Bot...")
        finally:
            cursor_control["enabled"] = False
            hotkeys.stop()
            cv2.destroyAllWindows()
            print("\nColour Bot stopped.")


if __name__ == "__main__":
    main()
