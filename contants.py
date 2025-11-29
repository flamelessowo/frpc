import enum

class MsgType(enum):
    CALL = 0
    REPLY = 1

class ReplyStat(enum):
    MSG_ACCEPTED = 0
    MSG_DENIED = 1

class AcceptStat(enum):
    SUCCESS = 0
    PROG_UNAVAIL = 1
    PROG_MISMATCH = 2
    PROC_UNVAIL = 3
    GARBAGE_ARGS = 4
    SYSTEM_ERR = 5

class RejectStat(enum):
    RPC_MISMATCH = 0
    AUTH_ERROR = 1

# AuthStat

# RPC MESSAGE:
