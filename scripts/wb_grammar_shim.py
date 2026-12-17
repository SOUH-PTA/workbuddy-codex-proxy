"""Launch workbuddy2api with a shim that downgrades lark grammar tools to text.

Codex 0.137 only supports `apply_patch_tool_type = "freeform"`, which makes it
emit a `custom` tool whose `format` is a lark grammar. The upstream CodeBuddy
backend only accepts the plain `text` format, so the proxy rejects the request
with "Custom grammar/constrained formats are not supported".

The proxy already knows how to translate a `custom` tool into an ordinary
function tool (custom -> function with a single string `input` parameter); it
just refuses a non-text `format`. This shim rewrites such formats to
`{"type": "text"}` before the proxy's translator sees them, which keeps the
patch outside the installed package and survives reinstalls.

Usage:
    python -m wb_grammar_shim            # run the proxy
    python -m wb_grammar_shim --check    # verify the shim is effective
"""
import sys


def install() -> bool:
    """Monkey-patch the proxy's tool translator to accept grammar formats."""
    from codebuddy_proxy import responses_tools

    original = responses_tools.ResponsesTools._add

    def patched(self, tool, namespace):
        if isinstance(tool, dict) and tool.get('type') == 'custom':
            fmt = tool.get('format')
            if isinstance(fmt, dict) and fmt.get('type') != 'text':
                tool = dict(tool)
                tool['format'] = {'type': 'text'}
                # keep the original grammar visible to the model as a hint
                definition = fmt.get('definition')
                if definition and not tool.get('description'):
                    tool['description'] = (
                        'Apply a patch to a file. The input must be a patch '
                        'in the expected format.\n' + definition
                    )
        return original(self, tool, namespace)

    responses_tools.ResponsesTools._add = patched
    return True


def check() -> int:
    """Verify the shim converts a grammar tool into a text-format tool."""
    from codebuddy_proxy.responses_tools import ResponsesTools

    install()
    body = {
        'tools': [{
            'type': 'custom',
            'name': 'apply_patch',
            'description': 'apply a patch',
            'format': {'type': 'grammar', 'syntax': 'lark',
                       'definition': 'start: begin_patch hunk+ end_patch'},
        }],
    }
    try:
        t = ResponsesTools(body)
    except Exception as exc:
        print('FAIL: shim not effective:', exc)
        return 1
    fmt = t.tools[0].get('format')
    print('OK: converted tool ->', t.tools[0].get('type'), t.tools[0].get('name'))
    print('    format =', fmt)
    return 0 if fmt in (None, {'type': 'text'}) else 1


def main() -> int:
    if '--check' in sys.argv:
        return check()
    install()
    from codebuddy_proxy.__main__ import main as proxy_main
    return proxy_main()


if __name__ == '__main__':
    raise SystemExit(main())
