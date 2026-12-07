"""Background TCP (HL7/ASTM) and RS-232 Serial listener manager for live lab analyzers."""

from __future__ import annotations

import logging
import socket
import threading
import time
from typing import Any, Dict, List, Optional

from backend.database import db_session
from backend.logic import now_iso
from backend.machine_bridge.parsers import (
    ASTM_ACK,
    ASTM_ENQ,
    ASTM_EOT,
    ASTM_ETB,
    ASTM_ETX,
    ASTM_STX,
    MLLP_END,
    MLLP_START,
    build_hl7_ack,
    parse_astm_message,
    parse_hl7_message,
    parse_kv_message,
    strip_astm_framing,
)
from backend.services import ingest_machine_payload

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None  # type: ignore

logger = logging.getLogger("lab.machine_bridge")


def list_serial_ports() -> List[Dict[str, str]]:
    if serial is None:
        return []
    ports = []
    for p in serial.tools.list_ports.comports():
        ports.append({"device": p.device, "description": p.description or p.device})
    return ports


class MachineWorker:
    """Thread wrapper for one enabled analyzer connection (TCP server or Serial reader)."""

    def __init__(self, machine_cfg: Dict[str, Any]) -> None:
        self.cfg = machine_cfg
        self.stop_event = threading.Event()
        self.thread: Optional[threading.Thread] = None
        self.status_text = "Starting"
        self.last_error = ""
        self._sock: Optional[socket.socket] = None

    def start(self) -> None:
        self.stop_event.clear()
        proto = (self.cfg.get("protocol") or "HL7_TCP").upper()
        if proto.endswith("_TCP"):
            target = self._run_tcp_server
        else:
            target = self._run_serial_reader
        self.thread = threading.Thread(target=target, name=f"Machine-{self.cfg['id']}", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self.status_text = "Stopped"

    def _run_tcp_server(self) -> None:
        host = self.cfg.get("host") or "0.0.0.0"
        port = int(self.cfg.get("port") or 5100)
        proto = (self.cfg.get("protocol") or "HL7_TCP").upper()
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((host, port))
            srv.listen(5)
            srv.settimeout(1.0)
            self._sock = srv
            self.status_text = f"Listening TCP {host}:{port}"
            self.last_error = ""
        except Exception as exc:
            self.status_text = "Error"
            self.last_error = str(exc)
            logger.warning("Failed to bind TCP %s:%s for %s: %s", host, port, self.cfg["name"], exc)
            return

        while not self.stop_event.is_set():
            try:
                conn, addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(
                target=self._handle_tcp_client, args=(conn, addr, proto), daemon=True
            ).start()

        try:
            srv.close()
        except Exception:
            pass

    def _handle_tcp_client(self, conn: socket.socket, addr: Any, proto: str) -> None:
        conn.settimeout(5.0)
        buf = bytearray()
        try:
            while not self.stop_event.is_set():
                try:
                    chunk = conn.recv(4096)
                except socket.timeout:
                    if buf and proto == "ASTM_TCP":
                        raw_text = strip_astm_framing(bytes(buf))
                        if raw_text.strip():
                            self._dispatch(raw_text, "ASTM_TCP")
                        buf.clear()
                    continue
                if not chunk:
                    break

                if proto == "HL7_TCP":
                    buf.extend(chunk)
                    while MLLP_END in buf:
                        end_idx = buf.index(MLLP_END)
                        frame = bytes(buf[:end_idx])
                        del buf[: end_idx + len(MLLP_END)]
                        if frame.startswith(MLLP_START):
                            frame = frame[len(MLLP_START) :]
                        raw_str = frame.decode("utf-8", errors="replace")
                        parsed = parse_hl7_message(raw_str)
                        ingest_machine_payload(
                            user_id=int(self.cfg.get("user_id") or 1),
                            machine_id=self.cfg["id"],
                            machine_name=self.cfg["name"],
                            protocol="HL7_TCP",
                            sample_id=parsed.sample_id,
                            raw_payload=raw_str,
                            parsed_results=parsed.results,
                        )
                        conn.sendall(build_hl7_ack(parsed.message_control_id))
                    # Also handle raw non-MLLP HL7 ending in double CR/LF if sent by simple client
                    if b"MSH|" in buf and b"OBX|" in buf and MLLP_START not in buf:
                        raw_str = bytes(buf).decode("utf-8", errors="replace")
                        buf.clear()
                        parsed = parse_hl7_message(raw_str)
                        ingest_machine_payload(
                            user_id=int(self.cfg.get("user_id") or 1),
                            machine_id=self.cfg["id"],
                            machine_name=self.cfg["name"],
                            protocol="HL7_TCP",
                            sample_id=parsed.sample_id,
                            raw_payload=raw_str,
                            parsed_results=parsed.results,
                        )
                        conn.sendall(build_hl7_ack(parsed.message_control_id))
                else:
                    # ASTM_TCP
                    for b in chunk:
                        if b == ASTM_ENQ:
                            buf.clear()
                            conn.sendall(bytes([ASTM_ACK]))
                        elif b == ASTM_EOT:
                            if buf:
                                raw_text = strip_astm_framing(bytes(buf))
                                if raw_text.strip():
                                    self._dispatch(raw_text, "ASTM_TCP")
                                buf.clear()
                        else:
                            buf.append(b)
                            if b in (ASTM_ETX, ASTM_ETB) or chunk.endswith(b"\n"):
                                if ASTM_STX in buf and (ASTM_ETX in buf or ASTM_ETB in buf):
                                    conn.sendall(bytes([ASTM_ACK]))
                    # Plain ASTM text without framing
                    if ASTM_STX not in buf and b"L|1" in buf:
                        raw_text = bytes(buf).decode("latin-1", errors="replace")
                        buf.clear()
                        self._dispatch(raw_text, "ASTM_TCP")
                        conn.sendall(bytes([ASTM_ACK]))
        except Exception as exc:
            logger.debug("TCP client %s closed: %s", addr, exc)
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _run_serial_reader(self) -> None:
        if serial is None:
            self.status_text = "Error"
            self.last_error = "pyserial is not installed"
            return

        port_name = self.cfg.get("serial_port") or "COM3"
        baud = int(self.cfg.get("baud_rate") or 9600)
        proto = (self.cfg.get("protocol") or "ASTM_SERIAL").upper()

        while not self.stop_event.is_set():
            try:
                with serial.Serial(port=port_name, baudrate=baud, timeout=0.5) as ser:
                    self.status_text = f"Connected {port_name} @ {baud}"
                    self.last_error = ""
                    buf = bytearray()
                    last_rx = time.monotonic()
                    while not self.stop_event.is_set():
                        data = ser.read(256)
                        if data:
                            last_rx = time.monotonic()
                            if proto == "ASTM_SERIAL":
                                for b in data:
                                    if b == ASTM_ENQ:
                                        buf.clear()
                                        ser.write(bytes([ASTM_ACK]))
                                    elif b == ASTM_EOT:
                                        if buf:
                                            raw_text = strip_astm_framing(bytes(buf))
                                            if raw_text.strip():
                                                self._dispatch(raw_text, proto)
                                            buf.clear()
                                    else:
                                        buf.append(b)
                                        if b == ord("\n") and (ASTM_ETX in buf or ASTM_ETB in buf):
                                            ser.write(bytes([ASTM_ACK]))
                            else:
                                buf.extend(data)
                        else:
                            if buf and (time.monotonic() - last_rx > 1.2):
                                raw_text = bytes(buf).decode("latin-1", errors="replace")
                                buf.clear()
                                self._dispatch(raw_text, proto)
            except Exception as exc:
                self.status_text = "Waiting for COM port"
                self.last_error = str(exc)
                time.sleep(3.0)

    def _dispatch(self, raw_text: str, proto: str) -> None:
        if proto.startswith("HL7"):
            parsed = parse_hl7_message(raw_text)
        elif proto.startswith("ASTM"):
            parsed = parse_astm_message(raw_text)
        else:
            parsed = parse_kv_message(raw_text)
        ingest_machine_payload(
            user_id=int(self.cfg.get("user_id") or 1),
            machine_id=self.cfg["id"],
            machine_name=self.cfg["name"],
            protocol=proto,
            sample_id=parsed.sample_id,
            raw_payload=raw_text,
            parsed_results=parsed.results,
        )


class MachineBridgeManager:
    """Manages all configured analyzer listeners."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._workers: Dict[int, MachineWorker] = {}

    def reload(self) -> None:
        with self._lock:
            for w in self._workers.values():
                w.stop()
            self._workers.clear()

            with db_session() as conn:
                rows = conn.fetchall("SELECT * FROM machines WHERE is_enabled = 1 ORDER BY id")
                for row in rows:
                    cfg = dict(row)
                    w = MachineWorker(cfg)
                    w.start()
                    self._workers[cfg["id"]] = w

    def stop_all(self) -> None:
        with self._lock:
            for w in self._workers.values():
                w.stop()
            self._workers.clear()

    def get_statuses(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with db_session() as conn:
            if user_id is not None:
                machines = conn.fetchall("SELECT * FROM machines WHERE user_id = ? ORDER BY id", (user_id,))
            else:
                machines = conn.fetchall("SELECT * FROM machines ORDER BY id")
        with self._lock:
            for m in machines:
                w = self._workers.get(m["id"])
                if w:
                    m["live_status"] = w.status_text
                    m["last_error"] = w.last_error
                else:
                    m["live_status"] = "Disabled" if not m["is_enabled"] else "Stopped"
                    m["last_error"] = ""
        return machines


bridge_manager = MachineBridgeManager()
