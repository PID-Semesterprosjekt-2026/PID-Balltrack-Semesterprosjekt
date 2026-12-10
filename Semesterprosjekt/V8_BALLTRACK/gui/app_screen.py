# app_screen.py
import tkinter as tk
from tkinter import ttk
import time

from V8_BALLTRACK.gui.widgets.control.setpoint_widget import SetpointWidget
from V8_BALLTRACK.gui.widgets.control.control_widget import ControlWidget
from V8_BALLTRACK.gui.widgets.control.servo_widget import ServoWidget

from V8_BALLTRACK.gui.widgets.pid.pid_widget import PIDWidget

from V8_BALLTRACK.gui.widgets.monitoring.plot_widget import PlotWidget
from V8_BALLTRACK.gui.widgets.monitoring.log_widget import LogWidget
from V8_BALLTRACK.gui.widgets.monitoring.footer_widget import FooterWidget
from V8_BALLTRACK.gui.widgets.monitoring.balltrack_visual_widget import BalltrackVisualWidget



class BalltrackApp:
    """
    Screen/HMI:
    - Plasserer faceplates/widgets
    - Binder dem mot tags (GuiTags) via bind()
    - Oppdaterer visning basert på tags.get_status()
    """

    def __init__(self, root: tk.Tk, tags):
        self.root = root
        self.tags = tags

        self._last_t = time.monotonic()


        self._configure_root()
        self._build_layout()
        self._bind_widgets()

        # UI refresh + cyclic controller update

        self._ui_poll()

    def _configure_root(self):
        self.root.title("Balltrack V8")
        w = self.root.winfo_screenwidth()
        h = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h - 40}")  # trekker fra ca. tittellinje/panel

    def _build_layout(self):
        main = tk.Frame(self.root)
        main.pack(fill="both", expand=True)

        # Setpoint alltid synlig øverst
        # Topp-rad: setpoint til venstre, start-knapp og stoppknapp til høyre
        # Topp-rad: setpoint til venstre, start/stopp til høyre
        top = tk.Frame(main)
        top.pack(fill="x", padx=8, pady=6)
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=0)

        self.setpoint = SetpointWidget(top)
        self.setpoint.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        frame_start = ttk.LabelFrame(top, text="Regulering")
        frame_start.grid(row=0, column=1, sticky="e", padx=(4, 0))

        self.btn_start = ttk.Button(frame_start, text="Start regulering", command=self._start_regulation)
        self.btn_start.pack(side="left", padx=8, pady=6)
        
        self.btn_stop = ttk.Button(frame_start, text="Stopp regulering", command=self._stop_regulation)
        self.btn_stop.pack(side="left", padx=(8), pady=6)

        # Fane-meny: hver side får full plass
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=6)

        # Fane 1: Balltrack-visualisering
        page_visual = tk.Frame(self.notebook)
        self.visual = BalltrackVisualWidget(page_visual)
        self.visual.pack(fill="both", expand=True, padx=4, pady=4)
        self.notebook.add(page_visual, text="Balltrack")

        # Fane 2: Plot
        page_plot = tk.Frame(self.notebook)
        self.plot = PlotWidget(page_plot)
        self.plot.pack(fill="both", expand=True)
        self.notebook.add(page_plot, text="Plot")

        # Fane 3: Kontroll (PID + control)
        page_ctrl = tk.Frame(self.notebook)
        page_ctrl.columnconfigure(0, weight=1)

        self.pid = PIDWidget(page_ctrl)
        self.pid.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
        self.notebook.add(page_ctrl, text="Kontroll")

        # Fane 4: Servo
        page_servo = tk.Frame(self.notebook)
        page_servo.columnconfigure(0, weight=1)
        
        self.servo = ServoWidget(page_servo)
        self.servo.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
        self.notebook.add(page_servo, text="Servo")

        # Fane 5: Logg
        page_log = tk.Frame(self.notebook)
        self.log = LogWidget(page_log)
        self.log.pack(fill="both", expand=True, padx=4, pady=4)
        self.notebook.add(page_log, text="Log")

        # Footer alltid synlig nederst
        self.footer = FooterWidget(main)
        self.footer.pack(fill="x", padx=8, pady=6)
        
    def _start_regulation(self):
        print("[APP] Start-knapp trykket")
        if hasattr(self.tags, "start"):
            self.tags.start()
        else:
            print("[APP] tags har ingen start()-metode")

    def _stop_regulation(self):
        print("[APP] Stopp-knapp trykket")
        if hasattr(self.tags, "stop"):
            self.tags.stop()
        else:
            print("[APP] tags har ingen stop()-metode")

    def _bind_widgets(self):
        for w in (self.setpoint, self.pid, self.servo, self.visual, self.plot, self.log, self.footer):
            if hasattr(w, "bind"):
                w.bind(self.tags)


    def _ui_poll(self):
        # NYTT: cyclic update av controller via tags
        now = time.monotonic()
        dt = now - self._last_t
        self._last_t = now

        # clamp dt for stabil oppførsel
        dt = max(0.0, min(0.2, dt))

        if hasattr(self.tags, "update"):
            self.tags.update(dt)

        status = {}
        if hasattr(self.tags, "get_status"):
            status = self.tags.get_status() or {}

        # Plot: gi den feltene den forventer
        if hasattr(self.plot, "update_plot"):
            self.plot.update_plot(
                status.get("setpoint", 0.0),
                status.get("pos", 0.0),
                status.get("u", 0.0),
                status.get("P", 0.0),
                status.get("I", 0.0),
                status.get("D", 0.0),
            )

        # Footer: unpack dict
        if hasattr(self.footer, "update_status"):
            self.footer.update_status(
                raw=status.get("raw", "---"),
                pos=status.get("pos", "---"),
                sp=status.get("setpoint", "---"),
                u=status.get("u", "---"),
                servo_us=status.get("pulse_us", "---"),
                mode=status.get("mode", "---"),
            )

        if hasattr(self.visual, "update_status"):
            self.visual.update_status(status)

        self.root.after(50, self._ui_poll)  # 20 Hz GUI refresh


def run_app(tags):
    root = tk.Tk()
    BalltrackApp(root, tags)
    root.mainloop()