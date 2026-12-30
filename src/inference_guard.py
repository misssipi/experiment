"""Deny ordinary Python file reads of private benchmark evidence at runtime."""
import os
import sys

def install():
    def audit(event,args):
        if event!='open' or not args or not isinstance(args[0],(str,bytes,os.PathLike)):return
        path=os.path.normcase(os.path.realpath(os.fsdecode(args[0]))).replace('\\','/').lower()
        if '/private_gold/' in path or any(x in path for x in ('phase1_oracle','phase1_v04_templates','build_formal_candidate','validate_formal_candidate')):
            raise PermissionError('Private benchmark evidence is unavailable in inference')
    sys.addaudithook(audit)
