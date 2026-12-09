# Project documents

| Location | Contents |
| --- | --- |
| [`proposals/`](proposals/) | Proposal drafts, the revised proposal source, and exported documents |
| [`reports/`](reports/) | SDP lab report format reference |
| [`assets/`](assets/) | Images used by project documents |

The editable source for the revised proposal is [`proposals/Revised_Employee_Workforce_Management_Proposal.md`](proposals/Revised_Employee_Workforce_Management_Proposal.md). From the repository root, run the following command to rebuild its DOCX, roff, and PDF copies:

```bash
python3 scripts/build_revised_proposal.py
```

The PDF export requires `preconv`, `tbl`, `groff`, and `ps2pdf`. Keep document edits in the Markdown source so the exported copies can be regenerated consistently. Other files in `proposals/` are reference or earlier proposal artifacts.
