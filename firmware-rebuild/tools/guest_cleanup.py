"""Best-effort disposal of owned oracle resources, preserving primary errors."""

def cleanup_resources(*, ownership=None, handles=(), guests=()):
    errors=[]
    steps=[]
    if ownership is not None:steps.append(('ownership',None,ownership))
    steps.extend(('observer',i,handle)for i,handle in reversed(list(enumerate(handles))))
    steps.extend(('guest',i,guest)for i,guest in reversed(list(enumerate(guests))))
    for kind,index,resource in steps:
        try:resource.close()
        except BaseException as error:
            errors.append({'kind':kind,'index':index,'error':repr(error)})
    return errors


def finish_cleanup(errors, primary_error):
    if not errors:return
    message='oracle resource cleanup errors: '+repr(errors)
    if primary_error is not None:
        primary_error.add_note(message)
        return
    raise RuntimeError(message)
