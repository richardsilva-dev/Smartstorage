from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from datetime import datetime, timezone

APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / "SmartStorage"
CONFIG = APP_DIR / "settings.json"
LOG = APP_DIR / "smartstorage.log"


def load_settings():
    if CONFIG.exists():
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    return {"sources": [], "destination": "", "threshold_gb": 100, "interval_days": 2, "delete_after_verify": False}


def save_settings(settings):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    temp = CONFIG.with_suffix(".tmp")
    temp.write_text(json.dumps(settings, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(CONFIG)


def free_gb(path):
    return shutil.disk_usage(path).free / (1024 ** 3)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def transfer(settings, force=False):
    sources = [Path(p).resolve() for p in settings["sources"]]
    destination = Path(settings["destination"]).resolve()
    if not destination.is_dir():
        raise ValueError("O SSD externo não está conectado ou o destino não existe.")
    if not sources:
        raise ValueError("Nenhuma pasta de origem foi autorizada.")
    if any(destination == src or destination in src.parents or src in destination.parents for src in sources):
        raise ValueError("O destino não pode ficar dentro de uma pasta de origem.")
    system_root = Path.home().anchor or str(Path.home())
    before = free_gb(system_root)
    result = {"when": datetime.now(timezone.utc).isoformat(), "free_before_gb": round(before, 2),
              "copied": 0, "deleted": 0, "skipped": 0, "errors": []}
    if not force and before >= float(settings["threshold_gb"]):
        result["message"] = "Espaço livre acima do limite. Nenhuma ação necessária."
        return result

    for source_root in sources:
        if not source_root.is_dir():
            result["errors"].append(f"Pasta não encontrada: {source_root}")
            continue
        for current, dirs, names in os.walk(source_root, followlinks=False):
            dirs[:] = [d for d in dirs if not (Path(current) / d).is_symlink()]
            for name in names:
                source = Path(current) / name
                try:
                    if source.is_symlink() or not source.is_file():
                        result["skipped"] += 1
                        continue
                    relative = source.relative_to(source_root)
                    target = destination / source_root.name / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target.exists():
                        if target.is_file() and target.stat().st_size == source.stat().st_size and digest(target) == digest(source):
                            verified = True
                        else:
                            stem, suffix, i = target.stem, target.suffix, 1
                            while target.exists():
                                target = target.with_name(f"{stem} ({i}){suffix}")
                                i += 1
                            verified = False
                    else:
                        verified = False
                    if not verified:
                        temp = target.with_name(target.name + ".smartstorage-part")
                        shutil.copy2(source, temp)
                        verified = temp.stat().st_size == source.stat().st_size and digest(temp) == digest(source)
                        if verified:
                            temp.replace(target)
                        else:
                            temp.unlink(missing_ok=True)
                            raise IOError("Falha na verificação SHA-256.")
                    result["copied"] += 1
                    if settings.get("delete_after_verify", False):
                        source.unlink()
                        result["deleted"] += 1
                except OSError as exc:
                    result["errors"].append(f"{source}: {exc}")
    result["free_after_gb"] = round(free_gb(system_root), 2)
    result["message"] = "Transferência concluída." if not result["errors"] else "Concluída com erros; consulte o log."
    return result


def run_scheduled():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=LOG, level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        settings = load_settings()
        result = transfer(settings)
        logging.info("%s", result)
        settings["last_run"] = result["when"]
        save_settings(settings)
        return 1 if result["errors"] else 0
    except Exception:
        logging.exception("Falha na execução automática")
        return 1


class App:
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        root.title("SmartStorage | Gerenciador de espaço")
        root.geometry("880x660")
        root.minsize(740, 570)
        root.configure(bg="#101827")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#101827")
        style.configure("Panel.TFrame", background="#1b293b")
        style.configure("TLabel", background="#101827", foreground="#e7eef8", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"), foreground="#ffffff")
        style.configure("Muted.TLabel", foreground="#9fb0c5")
        style.configure("Panel.TLabel", background="#1b293b", foreground="#e7eef8")
        style.configure("TButton", padding=8, font=("Segoe UI", 10))
        style.configure("Accent.TButton", background="#2878e5", foreground="white")
        style.map("Accent.TButton", background=[("active", "#1d65c5")])

        outer = ttk.Frame(root, padding=24)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="SmartStorage", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Monitoramento inteligente e seguro do seu armazenamento", style="Muted.TLabel").pack(anchor="w", pady=(2, 18))

        metrics = ttk.Frame(outer)
        metrics.pack(fill="x", pady=(0, 14))
        self.pc_space = tk.StringVar(value="—")
        self.ssd_space = tk.StringVar(value="—")
        self.metric(metrics, "ESPAÇO LIVRE NO PC", self.pc_space, 0)
        self.metric(metrics, "ESPAÇO LIVRE NO DESTINO", self.ssd_space, 1)

        tabs = ttk.Notebook(outer)
        tabs.pack(fill="both", expand=True)
        folders = ttk.Frame(tabs, padding=15)
        config = ttk.Frame(tabs, padding=15)
        history = ttk.Frame(tabs, padding=15)
        tabs.add(folders, text=" Pastas autorizadas ")
        tabs.add(config, text=" Automação ")
        tabs.add(history, text=" Histórico ")

        ttk.Label(folders, text="O SmartStorage só acessará as pastas adicionadas nesta lista.").pack(anchor="w", pady=(0, 10))
        self.folder_box = tk.Listbox(folders, bg="#1b293b", fg="#e7eef8", selectbackground="#2878e5",
                                     relief="flat", font=("Segoe UI", 10), height=9)
        self.folder_box.pack(fill="both", expand=True)
        row = ttk.Frame(folders)
        row.pack(fill="x", pady=10)
        ttk.Button(row, text="+ Adicionar pasta", command=self.add_folder, style="Accent.TButton").pack(side="left")
        ttk.Button(row, text="Remover selecionada", command=self.remove_folder).pack(side="left", padx=8)

        self.destination = tk.StringVar(value=self.settings.get("destination", ""))
        ttk.Label(config, text="Pasta de destino no SSD externo").grid(row=0, column=0, sticky="w", pady=5)
        ttk.Entry(config, textvariable=self.destination, width=55).grid(row=1, column=0, sticky="ew")
        ttk.Button(config, text="Selecionar…", command=self.choose_destination).grid(row=1, column=1, padx=8)
        ttk.Label(config, text="Iniciar quando o espaço livre ficar abaixo de (GB)").grid(row=2, column=0, sticky="w", pady=(18, 4))
        self.threshold = tk.StringVar(value=str(self.settings.get("threshold_gb", 100)))
        ttk.Entry(config, textvariable=self.threshold, width=12).grid(row=3, column=0, sticky="w")
        ttk.Label(config, text="Verificar a cada (dias)").grid(row=4, column=0, sticky="w", pady=(15, 4))
        self.interval = tk.StringVar(value=str(self.settings.get("interval_days", 2)))
        ttk.Spinbox(config, from_=1, to=30, textvariable=self.interval, width=10).grid(row=5, column=0, sticky="w")
        self.delete_originals = tk.BooleanVar(value=self.settings.get("delete_after_verify", False))
        ttk.Checkbutton(config, text="Excluir originais somente após verificar a cópia", variable=self.delete_originals).grid(row=6, column=0, sticky="w", pady=(18, 4))
        ttk.Label(config, text="Desativado por padrão. Sem essa opção, os arquivos são apenas copiados.", style="Muted.TLabel").grid(row=7, column=0, sticky="w")
        config.columnconfigure(0, weight=1)

        ttk.Label(history, text=f"Registro local: {LOG}", style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        self.log_box = tk.Text(history, bg="#1b293b", fg="#dce8f6", relief="flat", wrap="word")
        self.log_box.pack(fill="both", expand=True)
        ttk.Button(history, text="Atualizar", command=self.show_history).pack(anchor="e", pady=8)

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(14, 0))
        self.status = tk.StringVar(value="Adicione pastas e escolha o SSD para configurar.")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(side="left", fill="x", expand=True)
        ttk.Button(footer, text="Salvar e ativar", command=self.activate, style="Accent.TButton").pack(side="right")
        ttk.Button(footer, text="Verificar agora", command=self.check_now).pack(side="right", padx=8)
        self.refresh()

    def metric(self, parent, title, variable, column):
        panel = ttk.Frame(parent, style="Panel.TFrame", padding=15)
        panel.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        ttk.Label(panel, text=title, style="Panel.TLabel").pack(anchor="w")
        ttk.Label(panel, textvariable=variable, style="Panel.TLabel", font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(5, 0))
        parent.columnconfigure(column, weight=1)

    def refresh(self):
        try:
            self.pc_space.set(f"{free_gb(Path.home().anchor or str(Path.home())):.1f} GB")
        except OSError:
            self.pc_space.set("Indisponível")
        try:
            dest = self.destination.get()
            self.ssd_space.set(f"{free_gb(dest):.1f} GB" if dest and Path(dest).is_dir() else "Desconectado")
        except OSError:
            self.ssd_space.set("Desconectado")
        self.folder_box.delete(0, "end")
        for item in self.settings.get("sources", []):
            self.folder_box.insert("end", item)

    def add_folder(self):
        folder = filedialog.askdirectory(title="Selecione uma pasta autorizada")
        if folder:
            resolved = str(Path(folder).resolve())
            if resolved not in self.settings["sources"]:
                self.settings["sources"].append(resolved)
                self.refresh()

    def remove_folder(self):
        selected = self.folder_box.curselection()
        if selected:
            del self.settings["sources"][selected[0]]
            self.refresh()

    def choose_destination(self):
        folder = filedialog.askdirectory(title="Selecione a pasta no SSD externo")
        if folder:
            self.destination.set(folder)
            self.refresh()

    def collect(self):
        try:
            threshold, interval = float(self.threshold.get().replace(",", ".")), int(self.interval.get())
        except ValueError as exc:
            raise ValueError("Informe um limite numérico e um intervalo inteiro.") from exc
        if threshold <= 0 or not 1 <= interval <= 30:
            raise ValueError("O limite deve ser positivo e o intervalo deve estar entre 1 e 30 dias.")
        self.settings.update(destination=self.destination.get().strip(), threshold_gb=threshold,
                             interval_days=interval, delete_after_verify=self.delete_originals.get())
        return self.settings

    def activate(self):
        try:
            settings = self.collect()
            if not settings["sources"] or not settings["destination"] or not Path(settings["destination"]).is_dir():
                raise ValueError("Adicione pastas autorizadas e selecione um destino conectado.")
            save_settings(settings)
            if os.name != "nt":
                raise OSError("O agendamento automático está disponível no Windows.")
            cmd = APP_DIR / "run_smartstorage.cmd"
            cmd.write_text(f'@echo off\ncd /d "{Path(__file__).resolve().parent}"\n"{sys.executable}" -m smartstorage --run-once\n', encoding="utf-8")
            python = Path(sys.executable)
            if python.name.lower() == "python.exe" and python.with_name("pythonw.exe").exists():
                python = python.with_name("pythonw.exe")
            cmd.write_text(f'@echo off\ncd /d "{Path(__file__).resolve().parent.parent}"\n"{python}" -m smartstorage --run-once\n', encoding="utf-8")
            subprocess.run(["schtasks", "/Create", "/F", "/SC", "DAILY", "/MO", str(settings["interval_days"]),
                            "/ST", "09:00", "/TN", "SmartStorage-AutomaticCheck", "/TR", f'"{cmd}"'],
                           check=True, capture_output=True, text=True)
            self.status.set(f"Automação ativa: a cada {settings['interval_days']} dia(s), às 09:00.")
            messagebox.showinfo("SmartStorage", "Configurações salvas e automação ativada no Windows.")
        except Exception as exc:
            messagebox.showerror("Não foi possível ativar", str(exc))

    def check_now(self):
        try:
            settings = self.collect()
            save_settings(settings)
            result = transfer(settings, force=True)
            logging.basicConfig(filename=LOG, level=logging.INFO, encoding="utf-8")
            logging.info("%s", result)
            self.status.set(result["message"])
            self.refresh()
            messagebox.showinfo("Verificação concluída",
                                f"{result['message']}\nCopiados: {result['copied']}\nOriginais removidos: {result['deleted']}\nErros: {len(result['errors'])}")
        except Exception as exc:
            messagebox.showerror("Falha na verificação", str(exc))

    def show_history(self):
        self.log_box.delete("1.0", "end")
        try:
            self.log_box.insert("end", LOG.read_text(encoding="utf-8")[-20000:])
        except OSError:
            self.log_box.insert("end", "Ainda não há histórico.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-once", action="store_true")
    args = parser.parse_args()
    if args.run_once:
        raise SystemExit(run_scheduled())
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
