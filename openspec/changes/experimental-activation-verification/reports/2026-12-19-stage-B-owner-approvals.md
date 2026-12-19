# Owner approvals for the stage B planning and for B0 (2026-12-19)

Quoted from the owner's message of 2026-12-19 (after the presentation of the four pending decisions). Nothing here authorises the execution of stage B.

| Decision | Task | What the owner said | State |
|---|---|---|---|
| Merge of PR #142 | - | "Autorizo el merge del PR #142." | Done: merge commit `a2b4aa9`, CI and CodeQL green after the merge |
| Gemini call budget | 1.3, D12 | "Gemini: máximo 40 llamadas totales y 10 por paso." | Decided. **Still open:** the spending cap or budget alert in the owner's Google account (D12, safeguard 1); it is a GO condition before the first Gemini call |
| Policy `2026-12-v3` | 1.4, D10 | "Política 2026-12-v3 exclusivamente para pruebas con datos sintéticos, manteniendo pendientes las obligaciones legales y R-D10." | Approved for tests with synthetic data only. The six `[A COMPLETAR POR LA INSTITUCIÓN ...]` placeholders and R-D10 stay open; not a legal opinion; real students stay NO-GO |
| Administrator | 1.6, D13 | "Administrador sintético admin@seed.example.com, con MFA bajo mi control." | Address decided. **Still open:** where the one-time MFA secret is kept and who enrols it (to settle at 13.15) |
| Execution window | 1.7, D11 | "Opción 2 para la ventana de ejecución." | Option 2 chosen (prepare B0 now, window during the week of 21/12, first figures on Sunday 27/12 at 22:00 UTC-3). **Still open:** date and hours, the owner's presence, the cut-off |
| B0 | 13.18 to 13.22 | "Autorizo la preparación y verificación de B0 en entornos descartables." | Done, see `2026-12-19-stage-B0-preparation.md` |
| Not authorised | - | "No autorizo todavía la ejecución de la etapa B, modificaciones sobre la base persistente, activación de funcionalidades, llamadas a Gemini ni cambios en el workflow instalado." | Respected: no Gemini call, no write to the persistent database, no switch on, the installed workflow untouched |
