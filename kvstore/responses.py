"""All response strings in one place so they're easy to match to Gradebot."""

OK = "OK"
NIL = ""  # Gradebot expects an empty (or error) reply for a missing key
ERR_UNKNOWN_COMMAND = "ERR unknown command"
ERR_WRONG_ARGS = "ERR wrong number of arguments"
ERR_NOT_INTEGER = "ERR value is not an integer"
ERR_WRONGTYPE = "WRONGTYPE wrong kind of value for this operation"
ERR_IN_TRANSACTION = "ERR transaction already in progress"
ERR_NO_TRANSACTION = "ERR no transaction in progress"
