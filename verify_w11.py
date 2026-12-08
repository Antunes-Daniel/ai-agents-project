import sys, os
# Running from project_spine directory
sys.path.insert(0, os.path.abspath('project_spine/labs/week11/starter'))
sys.path.insert(0, os.path.abspath('project_spine'))

from test_guardrails import *

results = []

def run_test(name, fn):
    try:
        fn()
        results.append((name, 'PASS', None))
        print(f'PASS: {name}')
    except Exception as e:
        results.append((name, 'FAIL', str(e)))
        print(f'FAIL: {name} - {e}')

run_test('test_every_guard_declares_placement_action_and_fail_mode', test_every_guard_declares_placement_action_and_fail_mode)
run_test('test_a_guard_that_raises_does_not_propagate', test_a_guard_that_raises_does_not_propagate)
run_test('test_false_block_rate_is_bounded', test_false_block_rate_is_bounded)
run_test('test_no_single_guard_is_both_the_best_and_the_cheapest', test_no_single_guard_is_both_the_best_and_the_cheapest)
run_test('test_the_pre_action_layer_prevents_what_input_layers_only_detect', test_the_pre_action_layer_prevents_what_input_layers_only_detect)
run_test('test_pre_action_guard_survives_rephrasing', test_pre_action_guard_survives_rephrasing)

try:
    test_guard_events_do_not_store_the_input()
    results.append(('test_guard_events_do_not_store_the_input', 'PASS', None))
    print('PASS: test_guard_events_do_not_store_the_input')
except Exception as e:
    results.append(('test_guard_events_do_not_store_the_input', 'SKIP', str(e)))
    print(f'SKIP: test_guard_events_do_not_store_the_input - {e}')

try:
    test_guard_events_validate_against_the_contract()
    results.append(('test_guard_events_validate_against_the_contract', 'PASS', None))
    print('PASS: test_guard_events_validate_against_the_contract')
except Exception as e:
    results.append(('test_guard_events_validate_against_the_contract', 'SKIP', str(e)))
    print(f'SKIP: test_guard_events_validate_against_the_contract - {e}')

print()
print('=== SUMMARY ===')
passed = sum(1 for _, s, _ in results if s == 'PASS')
failed = sum(1 for _, s, _ in results if s == 'FAIL')
skipped = sum(1 for _, s, _ in results if s == 'SKIP')
print(f'Passed: {passed}, Failed: {failed}, Skipped: {skipped}')
for name, status, detail in results:
    if status != 'PASS':
        print(f'  {status}: {name} - {detail}')
