"""Restore a failed command listener without restarting the live page."""
def recover_command_listener():
    import gc
    for obj in gc.get_objects():
        cls = type(obj)
        if cls.__module__ != 'robosimstudio_real2sim_agent.wire' or cls.__name__ != 'ControlSocket':
            continue
        thread = obj.thread
        if thread is not None and not thread.is_alive() and not obj._stop.is_set():
            obj.start()
            print('[repair] restored the failed command listener; page process retained')
