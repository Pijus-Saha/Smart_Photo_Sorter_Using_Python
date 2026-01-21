# Universal Photo Sorter 📸

A high-performance, dark-mode Python application designed for rapidly culling and sorting thousands of photos. Built with `CustomTkinter`, it features smooth zooming, panning, undo functionality, and customizable hotkeys.

## 🚀 Features

- **⚡ Speed Sorting:** Instantly move photos to specific folders using hotkeys (1-9).
- **🔍 Zoom & Pan:** Scroll to zoom in on details; Click & Drag to pan around.
- **↩️ Undo System:** Made a mistake? Press `Z` or the Undo button to reverse the last action immediately.
- **⏯️ Auto-Resume:** Remembers exactly where you left off, even if you close the app.
- **🎨 Modern UI:** Sleek dark mode with blurred backgrounds for vertical photos.
- **ℹ️ Metadata:** Press `I` to view Camera Model and Date Taken.

## 🛠️ Installation

1.  **Clone the repository**:

    ```bash
    git clone [https://github.com/Pijus-Saha/Smart_Photo_Sorter_Using_Python.git](https://github.com/Pijus-Saha/Smart_Photo_Sorter_Using_Python.git)
    cd Universal-Photo-Sorter
    ```

2.  **Install the required libraries**:

    ```bash
    pip install -r requirements.txt
    ```

3.  **Setup Folders**:
    - Create a folder named `images` inside the project directory.
    - Paste all your photos (`.jpg`, `.png`, `.webp`, etc.) into that folder.

4.  **Run the App**:
    ```bash
    python sorter.py
    ```

## ⚙️ Configuration

You can customize the sorting folders by editing the `SORT_MAP` section at the top of `sorter.py`:

```python
# sorter.py

SORT_MAP = {
    "1": "Keep",       # Press 1 to move to 'Keep' folder
    "2": "Maybe",      # Press 2 to move to 'Maybe' folder
    "3": "Family",
    "4": "Work"
}
```
