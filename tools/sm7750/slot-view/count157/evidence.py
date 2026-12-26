"""Offline trial evidence only. Does not read EFI, bless boots or install updates."""
from dataclasses import dataclass
from uuid import UUID

@dataclass(frozen=True)
class Trial:
    model: str
    prior_boot: str
    expected_root: str
    entry: bytes
    stable: bytes
    loader: bytes

@dataclass(frozen=True)
class Observation:
    model: str
    boot: str
    selected: str
    count_path: str
    slot: str
    root: str
    menu_boot: str
    data_ready: bool

def matches(t, o, files, loader):
    try:
        current=UUID(o.boot)
        prior=UUID(t.prior_boot)
    except (ValueError,AttributeError,TypeError):
        return False
    if not current.int or not prior.int or current==prior or str(current)!=o.boot:
        return False
    name='banana-trial156-b+0-1.conf'
    return (t.model in ('retroid-duo','retroid-duo-lite-plus') and o.model==t.model
            and o.selected=='banana-trial156-b.conf'
            and o.count_path=='\\loader\\entries\\'+name
            and o.slot=='B' and o.root==t.expected_root
            and o.menu_boot==o.boot and o.data_ready is True
            and loader==t.loader and files.get(name)==t.entry
            and files.get('banana-stable-a.conf')==t.stable
            and set(files)=={name,'banana-stable-a.conf','banana-beta3-sm7750-shared.conf',
                             'banana-sm7750-recovery.conf'})
