# Configuration and parameters

Board creation uses a common configuration envelope plus fields declared by
the selected plugin's Pydantic model. The daemon exposes each plugin's JSON
schema through `GET /api/board-types`.

Parameter definitions are grouped into `generalParameters`, `groupParameters`,
and `channelParameters`. Each definition contains `name`, `type`,
`defaultValue`, `options`, and `description`. Numeric definitions may also use
inclusive `minimum` and `maximum` bounds.

Supported types are `boolean`, `integer`, `number`, and `string`. Validation is
strict: booleans are not integers and strings are not coerced to numbers.

The daemon validates parameter names, types, options, and bounds before calling
the driver. Drivers remain responsible for state-dependent checks such as
connection, power, calibration, acquisition, and hardware safety.

`GET /api/config` exports configured boards and configurable parameter values.
`POST /api/config` validates the complete document before replacing the current
in-memory configuration. Applying a valid configuration connects its boards so
that configured parameters can be sent to their drivers.

Configuration replacement is destructive and is not transactional across
hardware. After validation succeeds, Clavis disconnects and removes every
existing board before creating and connecting replacements. CLAVIS attempts each
replacement even if another board fails, then reports all failed boards and the
operation that failed. A failed board may be disconnected or only partially
configured; successfully configured boards are not rolled back. The API returns
an error for a partial application, and the CLI and TUI display that error.
Boards may continue operating after their control connection is closed; that
behavior is owned by each board plugin.

## Reusing board settings

In a JSON file loaded with `clavis config load run.conf` or the TUI's **Load
config** action, a board entry can inherit shared `config` and `parameters`
from another file. For example, save this as `samidare-base.json`:

```json
{
  "config": {"board_type": "samidare"},
  "parameters": {"global": {"trigger_threshold": 300, "gain": 2}}
}
```

Then save `run.conf` in the same directory:

```json
{
  "boards": [
    {
      "$extends": "./samidare-base.json",
      "config": {"board_id": "sam-100", "name": "SAM_A_100", "host": "192.0.2.100"}
    },
    {
      "$extends": "./samidare-base.json",
      "config": {"board_id": "sam-101", "name": "SAM_A_101", "host": "192.0.2.101"},
      "parameters": {"global": {"trigger_threshold": 700}}
    }
  ]
}
```

Both boards inherit `gain: 2`, but only the second overrides the threshold.
Objects merge recursively; arrays, scalars, and `null` replace inherited
values. An empty object does not clear inherited keys.

`$extends` takes one local file path relative to the run file, not the
working directory. The base is a board-entry object, not a `boards` list or
a full system config. Base files cannot themselves use `$extends`. Keep the
base files with the run file when moving it, and only load configs you trust.

The CLI and TUI expand the files locally before contacting the daemon.
Existing JSON files still work, REST requests use the expanded form, and
configuration dumps remain self-contained.

## Integer parameter input

CLI `KEY=VALUE` options and TUI integer parameter fields accept decimal,
`0x`/`0X` hexadecimal, and `0b`/`0B` binary input. For example:

```bash
clavis boards set-group my-board 2 mask=0xFFFFFFFF
clavis boards set-group my-board 2 mask=0b00001111
```

Actual parameter names and group IDs are provided by the board plugin.
Values are converted to integers before reaching the REST API, where plugin
type/range validation still applies. Decimal input with leading zeros stays
decimal (e.g. `0015` is 15); it is not interpreted as octal.

JSON configuration files and REST bodies must use decimal JSON numbers:
`{"mask": 4294967295}`, not hexadecimal literals or hexadecimal strings.
Group parameters are included in configuration export/import under
`parameters.groups`, keyed by the plugin's group IDs.
