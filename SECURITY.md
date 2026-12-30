# Security

Please report a security problem privately, not in a public issue:
https://github.com/NineTailFrame/kitsune-zip/security/advisories/new
("Security" tab, "Report a vulnerability"; you need a GitHub account).

Helpful: the version (`kitsunezip version`), your Windows version, what happened, and the zip file or the steps that
show it. This is a small spare-time project, so an answer may take some days.

Only the newest release gets fixes. Of special interest:
- a zip that writes outside its target folder, or over an existing file
- a zip that unpacks with wrong contents and no error
- a zip or file name that starts a program or loads a foreign DLL
- a crash or endless run from a damaged zip

Already known and described in the README: the program is not signed, it is not a virus scanner, and hidden data
between the files of a zip is not reported.
