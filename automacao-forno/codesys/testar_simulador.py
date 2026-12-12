# coding: utf-8
"""Runs the integration tests against the built-in CODESYS simulator."""
import os
import traceback

BASE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(BASE, "Forno_Industrial.project")
OUTPUTS = ("xAquecimento", "xEsteira", "xAlarme", "iPlacas")


class SimulatorTest:
    def __init__(self, runtime, log):
        self.runtime = runtime
        self.log = log
        self.passed = 0

    def step(self, label, expected, **inputs):
        for name, value in inputs.items():
            literal = ("TRUE" if value else "FALSE") if isinstance(value, bool) else str(value)
            self.runtime.set_prepared_value("PLC_PRG." + name, literal)
        if inputs:
            self.runtime.write_prepared_values()
        system.delay(200)
        values = [str(self.runtime.read_value("PLC_PRG." + k)).strip().upper() for k in OUTPUTS]
        # The simulator returns IEC typed literals, for example INT#0.
        actual = tuple(1 if v == "TRUE" else 0 if v == "FALSE"
                       else int(v.rsplit("#", 1)[-1]) for v in values)
        if actual != expected:
            raise AssertionError("%s | expected %s, received %s" % (label, expected, actual))
        self.passed += 1
        self.log("PASS %02d %s | heat=%d conveyor=%d alarm=%d count=%d" %
                 ((self.passed, label) + actual))

    def run(self):
        check = self.step
        check("Idle at 25 C", (0, 0, 0, 0), iTemperatura=25)
        check("Start and preheat", (1, 0, 0, 0), xPartida=True)
        check("Conveyor enabled at 29 C", (1, 1, 0, 0), iTemperatura=29, xPartida=False)
        check("Heat retained at 30 C", (1, 1, 0, 0), iTemperatura=30)
        check("First plate", (1, 1, 0, 1), xPresenca=True)
        check("Held sensor does not count again", (1, 1, 0, 1))
        check("Clear presence and reach 31 C", (0, 1, 0, 1), xPresenca=False, iTemperatura=31)
        check("Second plate", (0, 1, 0, 2), xPresenca=True)
        check("Heat remains off at 30 C", (0, 1, 0, 2), iTemperatura=30)
        check("Heat resumes below band, conveyor off", (1, 0, 0, 2), iTemperatura=28)
        check("Conveyor resumes, held presence ignored", (1, 1, 0, 2), iTemperatura=29)
        check("Vibration stops both outputs", (0, 0, 1, 2), xVibracao=True, xRearme=True)
        check("Held reset cannot clear alarm after recovery", (0, 0, 1, 2), xVibracao=False)
        check("Release reset", (0, 0, 1, 2), xRearme=False, xPresenca=False)
        check("Pulse reset, no auto restart", (0, 0, 0, 2), xRearme=True)
        check("Release reset", (0, 0, 0, 2), xRearme=False)
        check("New start", (1, 1, 0, 2), xPartida=True)
        check("45 C activates overtemperature alarm", (0, 0, 1, 2), xPartida=False, iTemperatura=45)
        check("Sensor fault prevents reset", (0, 0, 1, 2), iTemperatura=29, xFalhaSensor=True, xRearme=True)
        check("Fault removed, alarm held", (0, 0, 1, 2), xFalhaSensor=False, xRearme=False)
        check("Reset and clear counter stopped", (0, 0, 0, 0), xRearme=True, xZerar=True)
        check("Ready after releasing reset", (0, 0, 0, 0), xRearme=False, xZerar=False)
        check("Stop overrides simultaneous start", (0, 0, 0, 0), xPartida=True, xParada=True)
        check("Release stop with start held", (0, 0, 0, 0), xParada=False)
        check("Release start", (0, 0, 0, 0), xPartida=False)
        check("Start after stop", (1, 1, 0, 0), xPartida=True)
        check("Separate sensor fault stops both", (0, 0, 1, 0), xPartida=False, xFalhaSensor=True)


with open(os.path.join(BASE, "simulacao.log"), "w") as output:
    def log(s):
        output.write(str(s) + "\n")
        output.flush()

    p = None
    try:
        p = projects.open(TARGET)
        app = p.active_application
        device = p.find("Device", True)[0]
        device.set_simulation_mode(True)
        assert device.get_simulation_mode(), "No built-in simulation target; aborting login."
        log("Simulation mode confirmed; physical target not configured.")
        with online.create_online_application(app) as runtime:
            runtime.login(OnlineChangeOption.Try, True)
            try:
                runtime.start()
                for attempt in range(30):
                    if runtime.application_state == ApplicationState.run:
                        break
                    system.delay(100)
                assert runtime.application_state == ApplicationState.run
                log("Simulator is in RUN.")
                test = SimulatorTest(runtime, log)
                test.run()
                log("RESULT: %d checks passed." % test.passed)
            finally:
                runtime.stop()
                runtime.logout()
    except Exception:
        log(traceback.format_exc())
        for category in system.get_message_categories():
            for message in system.get_messages(category):
                log(message)
        raise
    finally:
        if p is not None:
            p.close()
