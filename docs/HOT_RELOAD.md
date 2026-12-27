# Hot reload and sender references

Install the hot reload extra in the environment running NOUS.

```sh
python -m pip install 'nous-lang[hot]'
nous run program.nous --hot
```

The all and dev extras also include Pyflakes. Ordinary compilation still permits a missing checker. Hot mode requires it at startup and when applying edits. If an edit fails the undefined-name check, the existing callbacks stay active. Correct the source and save it again. The check cannot detect every runtime type error.

A change in message declarations, policies or live listener delivery mode requires a coordinated restart. With a policy declared, so does turning recording on or off. Such an edit is refused and the running program keeps its souls and its policies. Plan for queued messages before restarting. In-process queues do not provide durable delivery.

## Python message fields

For a field declared as `SoulRef`, sending `self` transmits the current instance name as a string. A clone sends its assigned clone name on the parent channel. A quoted `"self"` stays literal. Optional references and lists of references use the same representation. This conversion applies to the sending instance. It does not stringify arbitrary objects or turn a name into an authenticated identity. Names can be reused across runs or worlds.

Regenerate Python output to pick up the compiler change. Existing generated modules retain their previous behavior.

## Python world configuration

Declare a public scalar in the world block, for example `telegram_chat = "demo"`, then refer to it as `world.config.telegram_chat`. The Python compiler embeds the referenced literal in the generated file. Do not put credentials or secrets there. Supported values are strings, booleans, integers and finite floats. A missing key, nested path or computed expression stops generation. An accepted reload uses the new generated value.

GateAlpha is a demonstration. Its chat value is a placeholder. The scanner expects a result dictionary with a data list of rows. Each row must have volume_24h, pair and composite_score. The volume and RSI checks operate per row. The Kelly handler must return a dictionary with edge and fraction. The sample requires compatible pricing entries and registered handlers. The two consumers of Scout_Signal share one queue. There is no guaranteed delivery to both.
