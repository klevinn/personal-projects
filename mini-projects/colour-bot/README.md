# Colour Bot: Real-Time Colour Tracking

Colour Bot is a small Python project that watches the screen, finds an object of a selected colour, and follows it in real time. It can also move the mouse towards the object, but this is turned off until you enable it.

I built this as a hands-on experiment with Python, OpenCV, and screen capture. It grew into a way to explore colour detection, tracking, motion calculations, position smoothing, and basic cursor control.

The project does not use machine learning. Instead, it uses traditional computer vision to find and follow objects by colour.

> **Project status:** Experimental learning project
>
> **Language:** Python
> **Main libraries:** OpenCV, NumPy, MSS, Pynput

---

## 1. What It Does

Colour Bot keeps capturing the screen and looking for pixels that match the colour you choose.

When it finds a match, it can:

- Detect objects by colour.
- Follow the selected object across frames.
- Work out its position, speed, direction, and acceleration.
- Draw a fading trail of its recent movement.
- Find the target again if it temporarily disappears or moves out of view.
- Move the mouse towards the target if cursor control is enabled.

The aim was not only to detect colour. It was to understand how several computer vision steps fit together in a real-time system.

## 2. How It Works

The program repeats this process:

```text
Capture the screen
        |
        v
Change the image to HSV
        |
        v
Find the selected colour
        |
        v
Find matching regions and contours
        |
        v
Choose the target
        |
        v
Smooth the target position
        |
        v
Calculate movement
        |
        v
Draw the trail and preview
        |
        v
Move the cursor, if enabled
        |
        └──── Repeat
```

Keeping each step separate makes the project easier to test and adjust.

---

## 3. Code Guide

The main logic is in `main.py`.

### 3.1 Screen Capture — `mss`

The bot uses `mss` to capture the screen continuously. It sends each captured frame to OpenCV for processing.

MSS is useful here because the bot captures many frames and needs that process to be reasonably fast.

A captured frame starts in BGRA format. The code converts it to BGR, then converts it to HSV:

```python
frame = np.array(sct.grab(monitor))
frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
```

This puts the image into the formats the rest of the OpenCV code expects.

### 3.2 Colour Detection — `detect_colour()`

This function finds pixels that look similar to the selected colour.

It uses HSV instead of comparing RGB values directly. HSV separates colour into three parts:

- **Hue:** The actual colour.
- **Saturation:** How strong or vivid the colour is.
- **Value:** How bright or dark the colour is.

The function creates a mask that keeps matching pixels and removes the rest.

Hue is circular. Red, for example, can appear near both ends of OpenCV's hue range. The code accounts for that instead of comparing hue values as a normal straight number line.

It also handles low-saturation colours separately. White and grey do not rely on hue in the same way as strongly coloured objects.

### 3.3 Candidate Regions — `get_candidates()`

After detection, the mask is checked for contours. A contour represents a connected region of matching pixels.

The code calculates each candidate's approximate centre and area. This gives the tracker a small list of possible targets instead of treating every matching pixel separately.

The `MIN_AREA` setting ignores regions smaller than 100 pixels.

### 3.4 Target Selection — `find_target()`

Colour detection alone is not enough to follow a particular object. For example, several objects might share the same colour.

`find_target()` uses the previous target position to choose the next candidate.

It uses two distance limits:

- `MAX_TRACK_DISTANCE`: The normal maximum distance between the old and new target position.
- `REACQUIRE_DISTANCE`: A wider distance used when normal tracking fails.

The basic process is:

1. Find candidate regions in the current frame.
2. Compare them with the previous target position.
3. Choose a nearby candidate.
4. If normal tracking fails, search over a wider distance.
5. Reset the tracking history when the target is reacquired.

This is a simple position-based tracker. If several similarly coloured objects are close together, the bot may sometimes switch between them.

### 3.5 Position Smoothing — `smooth_position()`

Object detection can be slightly noisy. This may make the tracking marker jump even when the target is moving smoothly.

The bot uses an exponential moving average:

```text
Smoothed Position =
    (Current Position × Alpha)
    + (Previous Position × (1 - Alpha))
```

`Alpha` controls how much the newest position affects the result:

- A higher value makes movement more responsive but may be less stable.
- A lower value makes movement smoother but may add delay.

The project uses `SMOOTHING = 0.55`, which balances responsiveness and stability.

### 3.6 Movement Calculations — `calculate_motion()`

Once a target is being tracked, the bot also calculates movement.

**Speed**

Speed is worked out by dividing distance by time:

```text
Speed = Distance / Time
```

The result is shown in pixels per second.

**Direction**

Direction comes from the horizontal and vertical change in position. It is grouped into eight directions:

- Up
- Down
- Left
- Right
- Up-left
- Up-right
- Down-left
- Down-right

**Acceleration**

Acceleration measures how quickly speed changes:

```text
Acceleration = Change in Speed / Time
```

The code smooths speed readings to reduce noise. It also clears the motion measurements after reacquisition or a large gap between observations. This stops an interrupted track from looking like an unusually fast movement.

Other movement limits in the code are:

- `SPEED_SMOOTHING = 0.35`
- `STATIONARY_THRESHOLD = 10`
- `MAX_MOTION_INTERVAL = 0.25`

### 3.7 Motion Trail — `draw_motion_trail()`

The trail shows where the target has recently moved.

It uses a `deque` with a maximum length:

```python
trail = deque(maxlen=40)
```

The code draws the saved positions with different brightness levels to create a fading effect. When the target is reacquired or tracking expires, the trail is cleared so unrelated movements do not get connected.

### 3.8 Cursor Movement — `move_cursor_towards()`

The bot can use `pynput` to move the mouse towards the detected target.

Instead of moving the cursor straight to every new position, it calculates movement over time. This keeps movement more consistent across different frame rates.

Important settings include:

- `CURSOR_MAX_SPEED`: The maximum cursor movement speed.
- `CURSOR_GAIN`: How strongly the cursor responds to its distance from the target.
- `CURSOR_DEADZONE`: Where the cursor stops moving because it is already close enough.

Cursor movement starts disabled. You can enable it or stop it with keyboard controls. The bot does not automatically click or type.

---

## 4. Problems and What I Learned

### 4.1 Choosing a Colour Format

**Problem:** RGB detection was not reliable when brightness or colour values changed.

**Experiment:** I switched to HSV and adjusted its matching limits.

**What I learned:** A colour format can make a big difference in computer vision. HSV keeps colour information separate from brightness, which helps with colour-based filtering.

### 4.2 Red and Low-Saturation Colours

**Problem:** HSV hue wraps around at the ends of its range. White and grey also have very low saturation.

**Experiment:** I added circular hue comparison and separate handling for low-saturation colours.

**What I learned:** Image processing needs to match the behaviour of the data. A simple number comparison can miss how colours actually behave.

### 4.3 Preview Window Feedback

**Problem:** The bot captures the entire screen, including its own preview window. Its own interface could become part of the detected image.

**Experiment:** I excluded the preview window's area from the detection mask.

**What I learned:** A real-time computer vision system should account for the images it creates itself. Otherwise, it may accidentally respond to its own output.

### 4.4 Tracking Instead of Just Detecting

**Problem:** Choosing the largest contour worked for simple scenes but became unreliable when multiple objects had the same colour.

**Experiment:** I added previous-position tracking and distance-based target selection.

**What I learned:** Detection and tracking solve different problems. Detection finds possible objects in one frame, while tracking tries to keep the same object across frames.

### 4.5 Losing and Finding the Target Again

**Problem:** The target could move too far between frames, causing normal tracking to fail.

**Experiment:** I added a wider reacquisition distance and a separate `REACQUIRED` status.

**What I learned:** A tracking system needs to handle temporary detection failures. A wider search also has a downside: it makes the system more likely to choose a different object.

### 4.6 Shaky Cursor Movement

**Problem:** Moving the cursor towards every new detected position caused unstable movement.

**Experiment:** I added position smoothing, a deadzone, speed limits, and time-based movement.

**What I learned:** Accurate detection is not enough for real-time control. The movement output also needs to be stable and responsive.

### 4.7 Reliable Movement Measurements

**Problem:** Frame delays or tracking interruptions could make speed and acceleration look misleading.

**Experiment:** I used time-based calculations, speed smoothing, and resets after reacquisition or a large tracking gap.

**What I learned:** Movement readings are only useful if the observations are reliable. Real-time systems need a way to handle missing or inconsistent data.

---

## 5. Keyboard Controls

| Shortcut | Function |
|---|---|
| `Ctrl + Alt + C` | Choose a new colour |
| `Ctrl + Alt + M` | Turn cursor movement on or off |
| `Ctrl + Alt + S` | Emergency stop |
| `Q` | Close the preview window |

Cursor movement starts disabled. Use the emergency stop if the cursor moves unexpectedly.

---

## 6. Tools Used

| Tool | Purpose |
|---|---|
| Python | Main programming language |
| OpenCV | Image processing, colour detection, and contour extraction |
| NumPy | Image arrays and numerical calculations |
| MSS | Captures the screen in real time |
| Pynput | Keyboard shortcuts and mouse control |
| Collections (`deque`) | Keeps recent tracking positions |

---

## 7. Running the Project

### Requirements

- Python 3
- OpenCV
- NumPy
- MSS
- Pynput

### Install

Open a terminal in the repository and enter the project directory:

```powershell
cd mini-projects\colour-bot
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it in Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the libraries:

```powershell
python -m pip install -r requirements.txt
```

Run the program:

```bash
python main.py
```

---

## 8. Current Limits

The bot works as a learning experiment, but it has several limits:

- **It depends on colour:** It can only detect objects based on the selected colour.
- **Objects can look the same:** It may confuse objects with similar colours.
- **Reacquisition is not perfect:** A wider search area can make it lock onto the wrong candidate.
- **It sees pixels, not objects:** It tracks screen pixels rather than understanding what the objects represent.
- **Full-screen processing takes work:** Capturing and processing the whole screen continuously can add overhead.

These limits give it room for further testing and improvement.

---

## 9. Final Thoughts

This project started as a small attempt to detect a colour on the screen and move the cursor towards it.

As I kept experimenting, it grew into a study of image segmentation, contour extraction, object tracking, smoothing, motion analysis, and real-time control.

The biggest lesson was that making something work once is different from making it work consistently. Many problems came from edge cases, noisy data, interrupted tracking, and finding a balance between fast responses and stable movement.

This project gave me a practical way to learn by building, testing, watching it fail in unexpected ways, and improving the code.

It is still a work in progress, but it has been a useful introduction to computer vision and real-time processing.

**Built as a personal learning and experimentation project.**
