
import cv2
import numpy as np
import mss
import time
import math
import threading

from pynput import mouse, keyboard
from pynput.mouse import Controller


# ==========================================
# CONFIGURATION
# ==========================================

MIN_AREA = 100
MAX_TRACK_DISTANCE = 250
SMOOTHING = 0.35

PERSISTENCE_SECONDS = 1.0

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

            rgb = tuple(
                int(x.strip())
                for x in value.split(",")
            )

            if len(rgb) != 3:
                raise ValueError

            if any(x < 0 or x > 255 for x in rgb):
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

    hsv = cv2.cvtColor(
        pixel,
        cv2.COLOR_RGB2HSV
    )

    return hsv[0, 0]


# ==========================================
# COLOUR DETECTION
# ==========================================

def detect_colour(screenshot, target_hsv):
    """Detect pixels similar to the selected colour."""

    bgr = cv2.cvtColor(
        screenshot,
        cv2.COLOR_BGRA2BGR
    )

    hsv = cv2.cvtColor(
        bgr,
        cv2.COLOR_BGR2HSV
    )

    h, s, v = [int(x) for x in target_hsv]

    if s < 40:

        match = (
            (np.abs(hsv[:, :, 1].astype(int) - s) <= 40)
            &
            (np.abs(hsv[:, :, 2].astype(int) - v) <= 50)
        )

    else:

        hue_diff = np.abs(
            hsv[:, :, 0].astype(int) - h
        )

        hue_diff = np.minimum(
            hue_diff,
            180 - hue_diff
        )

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


def find_target(candidates, previous_center):
    """Select the largest initial target or nearest existing target."""

    if not candidates:
        return None

    # Initial acquisition
    if previous_center is None:

        return max(
            candidates,
            key=lambda item: item["area"]
        )

    # Find nearest candidate
    nearest = min(
        candidates,
        key=lambda item: (
            (item["center"][0] - previous_center[0]) ** 2
            +
            (item["center"][1] - previous_center[1]) ** 2
        )
    )

    distance_squared = (
        (nearest["center"][0] - previous_center[0]) ** 2
        +
        (nearest["center"][1] - previous_center[1]) ** 2
    )

    if distance_squared > MAX_TRACK_DISTANCE ** 2:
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

    distance = math.sqrt(dx ** 2 + dy ** 2)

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

    x = int(
        alpha * current[0]
        + (1 - alpha) * previous[0]
    )

    y = int(
        alpha * current[1]
        + (1 - alpha) * previous[1]
    )

    return (x, y)


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    pick_requested = threading.Event()
    mouse_controller = Controller()

    with mss.MSS() as sct:

        monitor = sct.monitors[1]

        print("\n========== COLOUR BOT ==========")
        print("1. Enter RGB manually")
        print("2. Pick colour from screen")

        choice = input("\nChoose method: ")

        if choice == "1":

            target_rgb = get_manual_colour()

        elif choice == "2":

            target_rgb = pick_screen_colour(
                sct,
                monitor
            )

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

        # Keyboard shortcut
        def request_picker():
            pick_requested.set()

        hotkeys = keyboard.GlobalHotKeys({
            "<ctrl>+<alt>+c": request_picker
        })

        hotkeys.start()

        # Create preview
        cv2.namedWindow(
            PREVIEW_NAME,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            PREVIEW_NAME,
            PREVIEW_WIDTH,
            PREVIEW_HEIGHT
        )

        cv2.moveWindow(
            PREVIEW_NAME,
            PREVIEW_X,
            PREVIEW_Y
        )

        # Preview exclusion region
        mask_x1 = max(
            0,
            PREVIEW_X - monitor["left"] - 30
        )

        mask_y1 = max(
            0,
            PREVIEW_Y - monitor["top"] - 30
        )

        mask_x2 = min(
            monitor["width"],
            mask_x1 + 900
        )

        mask_y2 = min(
            monitor["height"],
            mask_y1 + 520
        )

        print("\n========== BOT STARTED ==========")
        print(f"Target RGB: {target_rgb}")
        print("CTRL + ALT + C: Change colour")
        print("Q: Quit")
        print("CTRL + C: Stop from terminal")

        print(f"Target persistence: {PERSISTENCE_SECONDS}s")

        try:

            while True:

                current_time = time.monotonic()

                # ------------------------------
                # CHANGE TARGET COLOUR
                # ------------------------------

                if pick_requested.is_set():

                    pick_requested.clear()

                    new_rgb = pick_screen_colour(
                        sct,
                        monitor
                    )

                    if new_rgb is not None:

                        target_rgb = new_rgb
                        target_hsv = rgb_to_hsv(target_rgb)

                        previous_center = None
                        last_seen_time = None
                        target_area = 0

                        print(f"\nNew target: {target_rgb}")

                # ------------------------------
                # SCREEN CAPTURE
                # ------------------------------

                screenshot = np.array(
                    sct.grab(monitor)
                )

                # ------------------------------
                # COLOUR DETECTION
                # ------------------------------

                mask = detect_colour(
                    screenshot,
                    target_hsv
                )

                # Exclude preview window from detection
                mask[
                    mask_y1:mask_y2,
                    mask_x1:mask_x2
                ] = 0

                contours, _ = cv2.findContours(
                    mask,
                    cv2.RETR_EXTERNAL,
                    cv2.CHAIN_APPROX_SIMPLE
                )

                candidates = get_candidates(
                    contours,
                    monitor
                )

                # ------------------------------
                # TARGET TRACKING
                # ------------------------------

                target = find_target(
                    candidates,
                    previous_center
                )

                status = "SEARCHING"
                display_center = None

                if target is not None:

                    # Confirmed detection
                    new_center = target["center"]

                    previous_center = smooth_position(
                        new_center,
                        previous_center
                    )

                    last_seen_time = current_time
                    target_area = target["area"]

                    display_center = previous_center
                    status = "TRACKING"

                elif (
                    previous_center is not None
                    and last_seen_time is not None
                    and current_time - last_seen_time <= PERSISTENCE_SECONDS
                ):

                    # Temporarily remember previous position
                    display_center = previous_center

                    status = "TARGET LOST - REMEMBERING"

                else:

                    # Persistence expired
                    previous_center = None
                    last_seen_time = None
                    target_area = 0

                    status = "SEARCHING"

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

                # Draw cursor if inside captured monitor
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

                    if status == "TRACKING":

                        target_colour = (0, 255, 0)

                    else:

                        target_colour = (0, 165, 255)

                    # Draw target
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

                    # Draw cursor-target line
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

                # ------------------------------
                # STATUS INFORMATION
                # ------------------------------

                cv2.putText(
                    preview,
                    f"STATUS: {status}",
                    (20, monitor["height"] - 90),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    preview,
                    f"RGB: {target_rgb}",
                    (20, monitor["height"] - 60),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                if distance is not None:

                    distance_text = f"DISTANCE: {distance:.1f}px"

                else:

                    distance_text = "DISTANCE: N/A"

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
                preview[
                    mask_y1:mask_y2,
                    mask_x1:mask_x2
                ] = (30, 30, 30)

                cv2.imshow(
                    PREVIEW_NAME,
                    preview
                )

                # ------------------------------
                # TERMINAL OUTPUT
                # ------------------------------

                if distance is not None:

                    print(
                        f"\rStatus: {status} "
                        f"| Cursor: ({cursor_x}, {cursor_y}) "
                        f"| Target: {display_center} "
                        f"| Distance: {distance:.1f}px "
                        f"| Area: {int(target_area)}       ",
                        end="",
                        flush=True
                    )

                else:

                    print(
                        f"\rStatus: {status} "
                        f"| Cursor: ({cursor_x}, {cursor_y})       ",
                        end="",
                        flush=True
                    )

                # ------------------------------
                # KEYBOARD CONTROLS
                # ------------------------------

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):
                    break

                time.sleep(0.03)

        except KeyboardInterrupt:

            print("\nStopping Colour Bot...")

        finally:

            hotkeys.stop()
            cv2.destroyAllWindows()

            print("\nColour Bot stopped.")


if __name__ == "__main__":
    main()
