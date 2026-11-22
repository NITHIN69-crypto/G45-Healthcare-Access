# Barrier feature eligibility

Question eligibility follows the NSS Schedule 25 item skip branches. Blank responses are missing/unknown within eligible branches; structurally inapplicable rows are outside the denominator. For barrier codes, a valid response not selecting a code does not establish absence of all barriers.

| feature | record_level | source_variable | eligible_households | households_with_valid_responses | households_reporting_barrier | percentage_among_eligible_respondents | household_missingness_percentage |
|---|---|---|---|---|---|---|---|
| hospital_public_nonuse:service_unavailability | L4 | b6i8 | 3061 | 3061 | 422 | 13.786344331917674 | 0.0 |
| hospital_public_nonuse:quality_or_doctor_unavailability | L4 | b6i8 | 3061 | 3061 | 907 | 29.630839594903627 | 0.0 |
| hospital_public_nonuse:facility_too_far | L4 | b6i8 | 3061 | 3061 | 217 | 7.089186540346292 | 0.0 |
| hospital_public_nonuse:long_wait | L4 | b6i8 | 3061 | 3061 | 380 | 12.414243711205488 | 0.0 |
| hospital_public_nonuse:financial_constraint | L4 | b6i8 | 3061 | 3061 | 17 | 0.5553740607644561 | 0.0 |
| hospital_public_nonuse:trusted_provider_preference | L4 | b6i8 | 3061 | 3061 | 1175 | 38.38614831754329 | 0.0 |
| hospital_public_nonuse:other_reason | L4 | b6i8 | 3061 | 3061 | 127 | 4.148970924534466 | 0.0 |
| ailment_public_source_nonuse:service_unavailability | L5 | b8i13 | 1996 | 1996 | 213 | 10.67134268537074 | 0.0 |
| ailment_public_source_nonuse:quality_or_doctor_unavailability | L5 | b8i13 | 1996 | 1996 | 613 | 30.711422845691384 | 0.0 |
| ailment_public_source_nonuse:facility_too_far | L5 | b8i13 | 1996 | 1996 | 168 | 8.41683366733467 | 0.0 |
| ailment_public_source_nonuse:long_wait | L5 | b8i13 | 1996 | 1996 | 281 | 14.07815631262525 | 0.0 |
| ailment_public_source_nonuse:financial_constraint | L5 | b8i13 | 1996 | 1996 | 3 | 0.15030060120240482 | 0.0 |
| ailment_public_source_nonuse:trusted_provider_preference | L5 | b8i13 | 1996 | 1996 | 756 | 37.875751503006015 | 0.0 |
| ailment_public_source_nonuse:other_reason | L5 | b8i13 | 1996 | 1996 | 83 | 4.158316633266533 | 0.0 |
| ailment_no_medical_advice:no_nearby_facility | L5 | b8i14 | 201 | 201 | 27 | 13.432835820895523 | 0.0 |
| ailment_no_medical_advice:facility_too_expensive | L5 | b8i14 | 201 | 201 | 12 | 5.970149253731344 | 0.0 |
| ailment_no_medical_advice:time_constraint | L5 | b8i14 | 201 | 201 | 3 | 1.492537313432836 | 0.0 |
| ailment_no_medical_advice:not_serious_enough | L5 | b8i14 | 201 | 201 | 114 | 56.71641791044776 | 0.0 |
| ailment_no_medical_advice:belief | L5 | b8i14 | 201 | 201 | 24 | 11.940298507462687 | 0.0 |
| ailment_no_medical_advice:other_reason | L5 | b8i14 | 201 | 201 | 32 | 15.92039800995025 | 0.0 |
| deceased_member_transportation_problem | L3 | b4c8 | 164 | 0 | 0 |  | 100.0 |
| L4:b7i8 | L4 | b7i8 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i12 | L4 | b7i12 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i13 | L4 | b7i13 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i15 | L4 | b7i15 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i16 | L4 | b7i16 | 4328 | 4328 |  |  | 0.0 |
| L5:b9i12 | L5 | b9i12 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i13 | L5 | b9i13 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i16 | L5 | b9i16 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i17 | L5 | b9i17 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i19 | L5 | b9i19 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i20 | L5 | b9i20 | 2513 | 2513 |  |  | 0.0 |
| hospitalisation_episodes | L4 | b6i1 | 5834 | 4328 |  |  | 25.81419266369558 |
| ailment_spells | L5 | b8i1 | 5834 | 2513 |  |  | 56.92492286595817 |

Transportation: L3 b4c8 code 5 is a deceased-member reason just before death, not a general transport measure. All 166 linked rural L3 records had a blank b4c8 response, so transportation-barrier prevalence is not estimable. L4/L5 transport expenditure is cost context, not a reported transport difficulty. Distance is represented by L4/L5 'facility too far'; no objective travel distance, network time, facility availability, or capacity fields were present. Healthcare expenditure amounts are context, not affordability barriers by themselves. See `skip_pattern_diagnostics.csv` for responses outside branches.
