# Test → design coverage (02-tests-r1)

DESIGN = DESIGN-abx.md v2.1. "(extra)" = gating check derived from explicit DESIGN text outside the "Tests" section.

## Unit (`abx/tests/`, 70 functions / 106 collected items)
| test | covers |
|---|---|
| test_allowlist::test_every_cdp_method_is_allowlisted | Key decision: CDP allowlist ("every Domain.method string in abx/ must be in this list") |
| test_allowlist::test_forbidden_methods_absent | allowlist "Never:" list (Runtime.enable, Console/Log/Network/Fetch, scrollIntoViewIfNeeded, insertText, …) |
| test_allowlist::test_scan_is_not_vacuous | allowlist test meaningful (core methods present) |
| test_allowlist::test_create_target_only_in_helper | `Target.createTarget` (always focus:false) — single call site |
| test_cdp::test_message_larger_than_1_mib | Tests→Unit "cdp.py handles a > 1 MiB message"; Layout cdp.py `max_size=None` |
| test_cdp::test_skips_events_and_other_ids | cdp.py send() returns the matching response |
| test_cdp::test_ids_unique_and_session_id_passed | cdp.py session attach / sessionId routing |
| test_cdp::test_error_response_raises_cdperror | cdp.py error handling |
| test_cdp::test_timeout_raises | cdp.py "send() with timeout (default 15 s)" |
| test_cdp::test_attach_flatten | allowlist `Target.attachToTarget (flatten)` |
| test_cdp::test_create_agent_target_never_steals_focus | Tests→Unit "createTarget helper called with a fake send sends newWindow:true, focus:false"; Chrome lifecycle |
| test_cdp::test_pick_new_tab_by_opener / _single_new_page_without_opener / _none_when_ambiguous_or_foreign | Chrome lifecycle "New tabs: adopt … openerId … single new page (never steal another agent's window)" |
| test_human::test_initial_pointer_near_centre_never_origin | abx click "unknown → random point near viewport centre, never (0,0)"; C10 |
| test_human::test_click_point_inside_inner_60_percent_and_not_fixed | abx click "Point: random inside inner 60 % of box"; C3 |
| test_human::test_path_starts_at_origin_ends_at_target (×4) | Tests→Unit "path starts at origin, ends at target" |
| test_human::test_path_ends_inside_target_box_when_aimed_at_click_point | "ends inside target" |
| test_human::test_path_intervals_8_to_16_ms_and_at_least_10_moves (×4) | "8–16 ms between moves"; Integration "≥10 mousemoves before each click"; C9 |
| test_human::test_path_duration_within_formula_25pct (×4) | "duration ≈ 250 + 120·log2(1+dist/width) ms ±25 %" |
| test_human::test_long_path_is_not_a_straight_line | "not a straight line for long moves"; "jittered control points"; C2 |
| test_human::test_path_progress_monotone_ish | "monotone-ish progress" |
| test_human::test_path_eases_in_and_out | "ease-in-out" |
| test_human::test_zero_length_move_does_not_crash | robustness of the same |
| test_human::test_hold_40_to_140_ms | "hold 40–140 ms"; C4 |
| test_human::test_us_table_covers_all_printable_ascii | "US-layout table (key, code, windowsVirtualKeyCode)"; Tests→Unit "key table has code/keyCode" |
| test_human::test_chars_outside_table_raise (×4) | "Characters outside the table → error" |
| test_human::test_char_events_unshifted / _capital_wrapped_in_shift / _shifted_symbol | "keyDown(text) … keyUp"; "shifted chars wrapped in ShiftLeft down/up with modifiers 8" |
| test_human::test_press_named_keys (×13) / test_press_enter_exact_fields / test_press_space_has_text | abx press key list; Enter `{key, code, text:"\r", windowsVirtualKeyCode:13}` |
| test_human::test_press_with_modifiers | "optional Shift+/Meta+/Alt+/Control+ prefixes" |
| test_human::test_press_unknown_raises (×4) | press: usage error for unknown keys |
| test_human::test_clear_sequence_select_all_without_text | `type --clear` exact sequence (MetaLeft, a with commands selectAll and no text, Backspace) |
| test_human::test_key_timings_shape_and_variance | "dwell 50–120 ms"; Tests→Unit "key timing sd > 5 ms"; C6 |
| test_human::test_key_timings_flight_distribution | "flight log-normal (median 140 ms, σ 0.45), occasional 300–900 ms pause" |
| test_human::test_key_timings_short_and_seeded_variation | C6 for short inputs |
| test_human::test_scroll_steps (×5) | "steps of 80–120 px, 30–90 ms apart"; abx scroll; C7 |
| test_pace::test_domain_of (×6) | Pacing "host minus leading www." |
| test_pace::test_pace_skipped / test_localhost_never_sleeps (×2) / test_abx_pace_0_never_sleeps | Configuration "ABX_PACE 0 disables sleeping … skipped for 127.0.0.1/localhost" |
| test_pace::test_sample_gap_lognormal (×2) / test_gap_medians | "gap log-normal: open median 5 s, other acts median 2.5 s, σ 0.4, × multiplier"; D1 CV ≥ 0.3 |
| test_pace::test_first_act_does_not_wait / test_after_then_before_sleeps_until_next_allowed / test_no_wait_once_gap_elapsed / test_domains_are_independent | "sleep until next_allowed[domain]"; "After: next_allowed = now + gap" |
| test_pace::test_cross_domain_act_sets_landed_domain | "if an act lands on a different domain, set next_allowed for that domain too" |
| test_pace::test_state_persists_across_instances | `$ABX_HOME/pacing.json`, fcntl lock (shared state) |
| test_pace::test_challenge_multiplier_doubles_caps_at_4_and_scales_gaps | "Challenge seen → multiplier ×2 (max 4), persisted" |
| test_pace::test_multiplier_decays_after_24h_without_challenge / test_recent_challenge_resets_decay_window | "decays back to 1 after 24 h without one" |
| test_snapshot::test_header_line | snapshot "header url · title" |
| test_snapshot::test_interactive_lines_with_backend_refs | "`- <role> "<name>" [eN]`"; "Refs are e<backendDOMNodeId>"; interactive roles + headings |
| test_snapshot::test_links_carry_url | "links always add -> <url> (AX url property)" |
| test_snapshot::test_named_static_text_kept_but_not_duplicated_inside_controls | "named static text" |
| test_snapshot::test_ignored_nodes_skipped_but_children_walked | "Skip ignored nodes" |
| test_snapshot::test_generic_wrappers_collapsed_and_indent_by_kept_ancestors | "collapse generic/none wrappers"; "indented outline" |
| test_snapshot::test_name_whitespace_collapsed | one line per node (choice, see REPORT) |
| test_snapshot::test_all_mode_keeps_named_non_interactive_nodes | "`--all` keeps every named node" |
| test_snapshot::test_truncation_note_and_line_boundary / test_default_cap_is_12000 | "Cap (default 12000 chars) with a truncation note" |
| test_snapshot::test_block_page_titles | Challenge detection: titles |
| test_snapshot::test_visible_vendor_iframes_trigger | Challenge detection: vendor iframe list |
| test_snapshot::test_invisible_cloudflare_jsd_iframe_does_not_trigger | "visible (≥ 30×30 px) — Cloudflare's invisible jsd 1×1 iframe on EZLinks must not trigger it" |

## Integration (`stealth-check/t_abx.py`, 43 gating checks + INFO lines)
| check | covers |
|---|---|
| launch: abx open launches Chrome and loads the probe page | Chrome lifecycle (launch if port dead); abx open; Integration "throwaway profile + port 9335" |
| launch: frontmost app restored after launch | (extra) "re-activate the recorded app (open -b)" |
| launch: exact Chrome flags | (extra) "Exact flags; nothing else (A1, A6)" |
| snapshot: header + refs + link urls | abx snapshot format, link `-> url` |
| snapshot: display:none honeypot not listed | Skip ignored nodes; D9 |
| click: >=10 mousemoves before the click | Integration "≥10 mousemoves before each click" |
| click: mousedown buttons==1, mouseup buttons==0, hold>=30ms | Integration "mousedown buttons==1"; hold 40–140 (C4) |
| click: act output ends with url=/title= | (extra) "each ends with url=… title=…" |
| type: value and keydowns == chars typed | Integration "keydowns == chars typed"; C5 |
| type: key code/keyCode set | Integration "key events carry code/keyCode" |
| type: Shift around capitals and shifted symbols | Integration "Shift around capitals" |
| type: key timing sd > 5 ms (dwell, flight) | C6 measured in page |
| type: field clicked before typing (no programmatic focus) | (extra) "type → click the field"; C12 |
| type --clear empties the field | Integration "`--clear` empties the field" |
| press Enter fields | (extra) abx press Enter fields |
| honeypot: opacity-0 link refused | Integration "click on a hidden honeypot link refused by abx"; guard opacity > 0.1; D9 |
| honeypot: off-screen input refused | Integration "off-screen input"; D9 |
| honeypot: covered button refused | (extra) guard "elementFromPoint … else error: not clickable (covered by <tag>)" |
| scroll container: inner button clicked via wheel | Integration "target inside a scrollable div"; C7/C11 |
| far target: page wheel-scrolled then clicked | abx click "wheel toward it"; C11 |
| scroll command: wheel steps | (extra) abx scroll |
| delayed render: wait --text | Integration "delayed-render section → settle + wait --text" |
| delayed render: wait --text timeout -> exit 1 | (extra) abx wait timeout; exit codes |
| new tab: target=_blank rel=noopener adopted | Integration "a target=_blank rel=noopener link → new-tab switch"; "report new tab: <url>" |
| new tab: act on adopted tab | "the agent's current target becomes it"; B5 on the new tab |
| stale ref refused after navigation | Integration "stale ref refused after navigation"; exact `error: stale ref, run snapshot` |
| back | (extra) abx back |
| settle: progressive page complete before snapshot | Settle rule (innerText stable 2 polls, readyState complete) |
| text / screenshot | (extra) abx text, abx screenshot |
| usage error exit 2 | (extra) exit code 2 |
| challenge: block page -> exit 3 + handoff message | (extra) Challenge detection: title, exit 3, message naming the agent window |
| challenge: multiplier bumped + screenshot | (extra) "bump multiplier, screenshot to the run dir" |
| action log: one JSON line per command, typed text redacted | (extra) Exit codes and logging |
| probe: webdriver false everywhere | Integration "webdriver false" (A1) |
| probe: no cdpNow/cdpEver | Integration "no cdpNow/cdpEver" (B1) |
| probe: no untrusted input | Integration "no untrusted input" (C1) |
| probe: no automation globals | B2 |
| probe: no input while hidden/unfocused (B5) | (extra) "Input commands send Emulation.setFocusEmulationEnabled" (B5) |
| probe: no scroll without wheel (C7/C11) | Probe counter "scroll-without-wheel" |
| probe: every mousedown preceded by >=10 moves, buttons==1 | Integration ≥10 moves; mousedown buttons |
| probe: never a mousemove at (0,0) (C10) | "never (0,0)" |
| focus: no focus steal during commands (lsappinfo) | Integration "no focus steal (lsappinfo) during commands" (excludes the launch and the new-tab click — see REPORT) |
| INFO focus: new-tab click activates Chrome? | measured only (finding F1 in REPORT) |
| INFO B6 focus/blur during each command | Integration "focus/blur events per command recorded" (B6, non-gating) |
| INFO click offset from centre | C3 measured |
