# Guarantees

What must never happen, each with the tests that show it. `scripts/check_repo.py`, part of `ci-fast`,
fails when a guarantee names no test, when a test does not exist, or when a gap has no row in
[Known debt](debt.md). Format: `- Test: path::name`, `- Planned: what (D1)` or
`- Not tested: what (D1)`; one line each.

## G1. A finding without its exact quote is never saved

- Test: tests/test_reading.py::test_an_invented_quote_is_refused_and_nothing_is_saved
- Test: tests/test_reading.py::test_a_scene_not_read_yet_cannot_be_quoted
- Test: tests/test_quotes_and_prose.py::test_a_short_or_wrong_quote_never_counts
- Test: tests/test_duel_calibrate_command.py::test_a_vote_quotes_the_version_it_chose
- Test: tests/test_flow.py::test_a_verdict_without_its_evidence_is_refused
- Test: tests/test_reading.py::test_what_nobody_there_would_say_is_a_problem_with_its_quote
- Test: tests/test_memory.py::test_a_note_without_its_evidence_is_refused

## G2. The command shows the reader neither the plan nor what comes next

- Test: tests/test_reading.py::test_the_reader_sees_one_scene_at_a_time_and_no_plan
- Test: tests/test_duel_calibrate_command.py::test_the_duel_swaps_the_order_and_hides_the_names
- Not tested: an agent that opens the files on its own (D4)

## G3. A changed text loses its approvals

- Test: tests/test_flow.py::test_a_whole_work_walks_every_stage
- Test: tests/test_reading.py::test_the_text_cannot_change_under_a_reading
- Test: tests/test_flow.py::test_a_new_title_needs_a_new_export
- Test: tests/test_reading.py::test_a_reading_of_another_folder_proves_nothing_about_the_work

## G4. Asking again does not remove a problem

- Test: tests/test_reading.py::test_clean_readings_must_outnumber_the_others
- Test: tests/test_flow.py::test_a_fix_stands_until_the_text_changes

## G5. In Claude Code, prose waits for its design and evidence is not written by hand

- Test: tests/test_flow.py::test_prose_is_locked_until_its_design_passes
- Test: tests/test_flow.py::test_evidence_cannot_be_written_by_hand
- Test: tests/test_flow.py::test_evidence_can_be_read_and_committed
- Test: tests/test_flow.py::test_the_guard_finds_the_work_from_a_folder_above
- Test: tests/test_flow.py::test_a_damaged_record_opens_nothing_and_says_so
- Not tested: every way in which a shell command can write a file (D4)

## G6. The hooks never lock the person out

- Test: tests/test_flow.py::test_hooks_say_nothing_outside_a_work_and_never_crash
- Test: tests/test_flow.py::test_a_one_shot_run_is_held_three_times_on_the_same_problems
- Test: tests/test_flow.py::test_a_guided_work_and_the_kickoff_are_never_held
- Test: tests/test_flow.py::test_a_planted_counter_cannot_hold_forever

## G7. Broken input is an error with its reason, never a crash

- Test: tests/test_cli_and_export.py::test_broken_input_is_exit_2
- Test: tests/test_cli_and_export.py::test_a_wrong_scene_name_or_encoding_is_exit_2
- Test: tests/test_design.py::test_hostile_shapes_are_problems_not_crashes
- Test: tests/test_reading.py::test_hostile_notes_are_refused
- Test: tests/test_reading.py::test_hostile_final_notes_are_refused
- Test: tests/test_reading.py::test_random_damage_to_a_note_never_crashes

## G8. A cut while saving keeps the notes already saved

- Test: tests/test_reading.py::test_a_cut_while_saving_keeps_the_previous_note
- Test: tests/test_reading.py::test_a_note_that_could_not_be_read_back_is_not_saved
- Test: tests/test_reading.py::test_records_saved_at_once_keep_every_one

## G9. A downloaded work cannot make the command read or write outside its folder

- Test: tests/test_reading.py::test_a_reading_id_cannot_leave_its_folder
- Test: tests/test_reading.py::test_a_reading_id_cannot_name_a_file_that_exists
- Test: tests/test_cli_and_export.py::test_links_are_not_followed
- Test: tests/test_cli_and_export.py::test_an_export_never_writes_through_a_link

## G10. An export does not overwrite what the person changed

- Test: tests/test_cli_and_export.py::test_a_file_the_person_edited_is_not_overwritten

## G11. No language is refused, and none is written without deciding how its people talk

- Test: tests/test_design.py::test_the_language_is_any_tag_and_says_its_place_when_it_matters
- Test: tests/test_design.py::test_a_language_without_a_list_brings_a_longer_one
- Test: tests/test_quotes_and_prose.py::test_words_are_counted_in_every_script
- Test: tests/test_quotes_and_prose.py::test_what_the_work_calls_foreign_is_vetoed_in_any_script
- Not tested: that a native speaker finds the result their own (D13)

## G12. No new scene is written on top of a contradiction that the memory holds

- Test: tests/test_memory.py::test_a_new_scene_waits_for_the_memory
- Test: tests/test_memory.py::test_a_note_belongs_to_the_exact_text
- Test: tests/test_memory.py::test_the_same_thing_with_another_value_is_a_contradiction
- Test: tests/test_memory.py::test_ages_leave_a_possible_birthday
- Test: tests/test_memory.py::test_nobody_is_in_two_places_at_once
- Test: tests/test_memory.py::test_nobody_acts_on_a_secret_before_learning_it
- Not tested: a contradiction that the archivist does not write down (D16)

## G13. No article is finished while a sentence is unchecked or goes beyond its sources

- Test: tests/test_article.py::test_an_article_walks_every_stage
- Test: tests/test_verify.py::test_no_sentence_is_skipped
- Test: tests/test_verify.py::test_a_text_is_cut_into_sentences
- Test: tests/test_verify.py::test_a_note_belongs_to_the_exact_words
- Test: tests/test_verify.py::test_a_claim_without_its_evidence_is_refused
- Test: tests/test_article.py::test_a_claim_that_does_not_stand_stops_the_article
- Test: tests/test_verify.py::test_a_number_is_in_the_quote_or_is_explained
- Test: tests/test_verify.py::test_a_number_cannot_hide_among_the_opinions
- Test: tests/test_verify.py::test_words_in_quotation_marks_are_the_ones_said
- Test: tests/test_verify.py::test_invented_words_pass_neither_as_an_opinion_nor_joined_nor_with_a_sum
- Test: tests/test_article.py::test_a_changed_section_or_headline_is_checked_again
- Test: tests/test_article.py::test_a_link_goes_to_a_source_that_was_read
- Not tested: that the words quoted mean what the claim says, or that every claim of a sentence is listed (D17)

## G14. Downloading a source does not reach the person's own network

- Test: tests/test_page.py::test_the_command_does_not_open_the_persons_own_network
- Test: tests/test_page.py::test_without_names_the_name_itself_must_be_public
- Test: tests/test_page.py::test_a_page_that_cannot_be_read_is_refused
- Not tested: a name whose address changes between the check and the download (D18)
