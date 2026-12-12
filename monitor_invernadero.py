import csv
import threading
import time
from collections import deque
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

import serial
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# Configuración de comunicación (coherente con Fase 3)
PUERTO_SERIAL = "COM3"
BAUDIOS = 115200
MAX_PUNTOS = 60
ARCHIVO_CSV = "registro_invernadero.csv"


class MonitorInvernaderoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Monitor y Control - Invernadero Automatizado ESP32")
        self.root.geometry("980x640")
        self.root.configure(bg="#F4F6F8")

        self.ejecutando = True
        self.conexion = None

        # Búferes circulares para las gráficas en tiempo real
        self.tiempos = deque(maxlen=MAX_PUNTOS)
        self.temps = deque(maxlen=MAX_PUNTOS)
        self.hum_aire = deque(maxlen=MAX_PUNTOS)
        self.hum_suelo = deque(maxlen=MAX_PUNTOS)

        self._construir_interfaz()
        self._inicializar_csv()

        # Hilo independiente para no bloquear la ventana gráfica
        self.hilo_serial = threading.Thread(target=self._leer_puerto_serial, daemon=True)
        self.hilo_serial.start()

        self.root.after(1000, self._actualizar_graficas)
        self.root.protocol("WM_DELETE_WINDOW", self._cerrar_aplicacion)

    def _construir_interfaz(self):
        # Encabezado y estado de conexión
        frame_top = tk.Frame(self.root, bg="#1E3A2F", pady=10, padx=15)
        frame_top.pack(fill="x")

        tk.Label(
            frame_top,
            text="SISTEMA DE MONITOREO - INVERNADERO AUTOMATIZADO ESP32",
            fg="white",
            bg="#1E3A2F",
            font=("Arial", 13, "bold"),
        ).pack(side="left")

        self.lbl_conexion = tk.Label(
            frame_top,
            text="Estado Serial: Conectando...",
            fg="#A7F3D0",
            bg="#1E3A2F",
            font=("Arial", 10, "bold"),
        )
        self.lbl_conexion.pack(side="right")

        # Banner de alarmas
        self.lbl_alarma = tk.Label(
            self.root,
            text="SISTEMA OPERANDO EN RANGO NORMAL",
            bg="#D1FAE5",
            fg="#065F46",
            font=("Arial", 10, "bold"),
            pady=6,
        )
        self.lbl_alarma.pack(fill="x", padx=15, pady=(10, 5))

        # Tarjetas de variables físicas
        frame_vars = tk.Frame(self.root, bg="#F4F6F8")
        frame_vars.pack(fill="x", padx=15, pady=5)

        self.var_temp = tk.StringVar(value="--.- °C")
        self.var_haire = tk.StringVar(value="--.- %")
        self.var_hsuelo = tk.StringVar(value="--.- %")
        self.var_modo = tk.StringVar(value="MODO: --")

        self._crear_tarjeta(frame_vars, "Temperatura Aire", self.var_temp, "#B91C1C", 0)
        self._crear_tarjeta(frame_vars, "Humedad Relativa", self.var_haire, "#1D4ED8", 1)
        self._crear_tarjeta(frame_vars, "Humedad de Suelo", self.var_hsuelo, "#047857", 2)
        self._crear_tarjeta(frame_vars, "Operación FSM", self.var_modo, "#374151", 3)

        # Estado de actuadores
        frame_act = tk.Frame(self.root, bg="white", bd=1, relief="solid", pady=8, padx=10)
        frame_act.pack(fill="x", padx=15, pady=5)

        self.lbl_vent = tk.Label(frame_act, text="Ventilador 12V: OFF", font=("Arial", 10, "bold"), fg="#4B5563", bg="white")
        self.lbl_vent.pack(side="left", expand=True)

        self.lbl_bomba = tk.Label(frame_act, text="Bomba Riego 12V: OFF", font=("Arial", 10, "bold"), fg="#4B5563", bg="white")
        self.lbl_bomba.pack(side="left", expand=True)

        self.lbl_servo = tk.Label(frame_act, text="Ventana Cenital: 0°", font=("Arial", 10, "bold"), fg="#4B5563", bg="white")
        self.lbl_servo.pack(side="left", expand=True)

        # Figura Matplotlib con 3 subgráficas
        self.fig = Figure(figsize=(9.2, 3.8), dpi=100)
        self.ax_temp = self.fig.add_subplot(131)
        self.ax_haire = self.fig.add_subplot(132)
        self.ax_hsuelo = self.fig.add_subplot(133)
        self.fig.tight_layout(pad=2.5)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=15, pady=(5, 12))

    def _crear_tarjeta(self, padre, titulo, variable, color, col):
        padre.columnconfigure(col, weight=1)
        card = tk.Frame(padre, bg="white", bd=1, relief="solid", padx=10, pady=8)
        card.grid(row=0, column=col, sticky="ew", padx=5)
        tk.Label(card, text=titulo, bg="white", fg="#6B7280", font=("Arial", 9)).pack()
        tk.Label(card, textvariable=variable, bg="white", fg=color, font=("Arial", 15, "bold")).pack()

    def _inicializar_csv(self):
        with open(ARCHIVO_CSV, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["FechaHora", "Tiempo_ms", "TempAire_C", "HumAire_%", "HumSuelo_%", "Servo_deg", "Ventilador", "Bomba", "Modo"])

    def _procesar_trama(self, linea):
        if not linea.startswith("$DAT,"):
            return

        partes = linea.strip().split(",")
        if len(partes) != 9:
            return

        try:
            t_ms = int(partes[1])
            temp = float(partes[2])
            h_aire = float(partes[3])
            h_suelo = float(partes[4])
            servo = int(partes[5])
            vent = int(partes[6])
            bomba = int(partes[7])
            modo = partes[8]

            # Validación de rangos físicos
            if not (0 <= h_suelo <= 100 and 0 <= servo <= 90 and modo in ("A", "M")):
                return

            self.root.after(0, self._actualizar_panel, t_ms, temp, h_aire, h_suelo, servo, vent, bomba, modo)

            with open(ARCHIVO_CSV, mode="a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([datetime.now().strftime("%H:%M:%S"), t_ms, temp, h_aire, h_suelo, servo, vent, bomba, modo])

        except ValueError:
            pass  # Ignora tramas corruptas por ruido en el arranque

    def _actualizar_panel(self, t_ms, temp, h_aire, h_suelo, servo, vent, bomba, modo):
        self.tiempos.append(round(t_ms / 1000.0, 1))
        self.temps.append(temp if temp > -10 else 0.0)
        self.hum_aire.append(h_aire if h_aire >= 0 else 0.0)
        self.hum_suelo.append(h_suelo)

        self.var_temp.set("FALLA" if temp <= -1.0 else f"{temp:.1f} °C")
        self.var_haire.set("FALLA" if h_aire < 0 else f"{h_aire:.1f} %")
        self.var_hsuelo.set(f"{h_suelo:.1f} %")
        self.var_modo.set("AUTOMÁTICO (A)" if modo == "A" else "MANUAL (M)")

        self.lbl_vent.config(text=f"Ventilador 12V: {'ON' if vent else 'OFF'}", fg="#047857" if vent else "#4B5563")
        self.lbl_bomba.config(text=f"Bomba Riego 12V: {'ON' if bomba else 'OFF'}", fg="#1D4ED8" if bomba else "#4B5563")
        self.lbl_servo.config(text=f"Ventana Cenital: {servo}°", fg="#B45309" if servo > 0 else "#4B5563")

        # Evaluación de alarmas visuales
        if temp <= -1.0 or h_aire < 0:
            self.lbl_alarma.config(text="ALARMA: FALLA DE COMUNICACIÓN CON SENSOR DHT22", bg="#FEE2E2", fg="#991B1B")
        elif temp >= 35.0:
            self.lbl_alarma.config(text=f"ALARMA CRÍTICA: SOBRETEMPERATURA ({temp:.1f} °C >= 35.0 °C)", bg="#FEE2E2", fg="#991B1B")
        elif h_suelo <= 30.0:
            self.lbl_alarma.config(text=f"AVISO: SUSTRATO SECO ({h_suelo:.1f} %) - RIEGO ACTIVO", bg="#FEF3C7", fg="#92400E")
        else:
            self.lbl_alarma.config(text="SISTEMA OPERANDO EN RANGO NORMAL", bg="#D1FAE5", fg="#065F46")

    def _leer_puerto_serial(self):
        while self.ejecutando:
            try:
                if self.conexion is None or not self.conexion.is_open:
                    self.conexion = serial.Serial(PUERTO_SERIAL, BAUDIOS, timeout=1)
                    self.root.after(0, lambda: self.lbl_conexion.config(text=f"Conectado ({PUERTO_SERIAL} @ {BAUDIOS})", fg="#A7F3D0"))

                linea = self.conexion.readline().decode("utf-8", errors="ignore")
                if linea:
                    self._procesar_trama(linea)
            except serial.SerialException:
                self.conexion = None
                self.root.after(0, lambda: self.lbl_conexion.config(text="Sin conexión USB - Reintentando...", fg="#FCA5A5"))
                time.sleep(2)

    def _actualizar_graficas(self):
        if len(self.tiempos) > 1:
            t = list(self.tiempos)

            self.ax_temp.clear()
            self.ax_temp.plot(t, list(self.temps), color="#DC2626", linewidth=1.8)
            self.ax_temp.axhline(28.0, color="#991B1B", linestyle="--", linewidth=0.9)
            self.ax_temp.set_title("Temperatura (°C)", fontsize=9)
            self.ax_temp.grid(True, alpha=0.3)

            self.ax_haire.clear()
            self.ax_haire.plot(t, list(self.hum_aire), color="#2563EB", linewidth=1.8)
            self.ax_haire.set_title("Humedad Aire (%)", fontsize=9)
            self.ax_haire.grid(True, alpha=0.3)

            self.ax_hsuelo.clear()
            self.ax_hsuelo.plot(t, list(self.hum_suelo), color="#059669", linewidth=1.8)
            self.ax_hsuelo.axhline(30.0, color="#065F46", linestyle="--", linewidth=0.9)
            self.ax_hsuelo.set_title("Humedad Suelo (%)", fontsize=9)
            self.ax_hsuelo.grid(True, alpha=0.3)

            self.canvas.draw()

        if self.ejecutando:
            self.root.after(1000, self._actualizar_graficas)

    def _cerrar_aplicacion(self):
        self.ejecutando = False
        if self.conexion and self.conexion.is_open:
            self.conexion.close()
        self.root.destroy()


if __name__ == "__main__":
    ventana = tk.Tk()
    app = MonitorInvernaderoApp(ventana)
    ventana.mainloop()
