# coding: utf-8
"""Executed by the CODESYS ScriptEngine, not by CPython."""
import os
import traceback

base = os.path.dirname(os.path.abspath(__file__))
target = os.path.join(base, "Forno_Industrial.project")


def run(log):
    def report(s):
        log.write(str(s) + "\n")
        log.flush()

    project = None
    try:
        descriptions = list(device_repository.get_all_devices(name="Control Win", source=None))
        for dev in descriptions:
            report((dev.device_info.name, dev.device_id.id, dev.device_id.version))
        if not descriptions:
            raise RuntimeError("CODESYS Control Win missing in the device repository.")
        descriptions.sort(key=lambda d: tuple(int(n) for n in d.device_id.version.split(".")), reverse=True)
        selected = next((d for d in descriptions if "x64" in d.device_info.name.lower()), descriptions[0])
        report("Device selected: " + selected.device_info.name + " " + selected.device_id.version)
        if os.path.exists(target):
            raise RuntimeError("Use a new output path to preserve the previous project.")
        project = projects.create(target)
        device = project.add("Device", selected.device_id)
        app = project.active_application
        report("Application: " + app.get_name())
        app.import_xml(os.path.join(base, "FB_Forno.xml"))
        pou = app.create_program("PLC_PRG")
        with open(os.path.join(base, "PLC_PRG.decl.st"), "r") as f:
            pou.textual_declaration.replace(f.read())
        with open(os.path.join(base, "PLC_PRG.st"), "r") as f:
            pou.textual_implementation.replace(f.read())
        cfg = next((c for c in app.get_children() if c.is_task_configuration), None)
        if cfg is None:
            cfg = app.create_task_configuration()
        task = cfg.create_task("MainTask")
        task.kind_of_task = KindOfTask.Cyclic
        task.interval = "T#20ms"
        task.pous.add("PLC_PRG")
        project.save()
        report("PROJECT SAVED")
        app.build()
        for cat in system.get_message_categories():
            for msg in system.get_messages(cat):
                report(msg)
        report("BUILD FINISHED")
    except Exception:
        report(traceback.format_exc())
        raise
    finally:
        if project is not None:
            project.close()


with open(os.path.join(base, "compilacao.log"), "w") as log:
    run(log)
