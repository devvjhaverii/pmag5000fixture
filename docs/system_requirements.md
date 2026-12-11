# ProMag Fixture – System Requirements
 
Each requirement has an ID, the requirement itself, and how it will be verified.
 
| ID | Requirement | Verification |
|---|---|---|
| SR-001 | The fixture shall perform repeated actuation of the ProMag device for ≥ 5,000 consecutive cycles | Run 3 devices for 5,000 cycles each without intervention |
| SR-002 | The fixture shall actuate the lever about a circular arc with a radius of 34.8 ± 1.5 mm from the pivot pin's centre | Track the contact point in slow-motion video against the pivot |
| SR-003 | The fixture shall exert a maximum force of 16 lbs on the lower lever during lever actuation | Measure using a load cell at the lever contact point for 30 strokes |
| SR-004 | The fixture shall rotate the lever 53.21° ± 1° for the stylet hub | Measure lever angle using an encoder or video over 30 strokes |
| SR-005 | The fixture shall rotate the lower lever 51.45° ± 1° for the cannula hub | Measure lever angle using an encoder or video over 30 strokes |
| SR-006 | The fixture shall stay in contact with the lever throughout cocking and return, with no separation | Inspect slow-motion video of full cycles, looking for a gap |
| SR-007 | The ProMag shall move ≤ 0.1 mm in any direction under peak actuation and firing loads | Measure device movement with a dial indicator over 30 cycles at 0, 1,000, 2,500 and 5,000 cycles |
| SR-008 | The fixture's clamp shall leave no visible marks on the device housing after 5,000 cycles | Photograph the housing at 10× magnification before and after a 5,000-cycle run |
| SR-009 | The lever speed should decelerate to 0 m/s at the end of its return | Slow-motion video of the return, frame-by-frame speed at the end of travel |
| SR-010 | The fixture shall detect that hub 1 has latched and stays latched for ≥ 1 s | Inspect normal cycles plus deliberate failures for 59 trials |
| SR-011 | The fixture shall detect that hub 2 has latched and stays latched for ≥ 1 s | Inspect normal cycles plus deliberate failures for 59 trials |
| SR-012 | The fixture shall detect that both hubs fired within 20 ms of the trigger | Record 30 shots with high-speed video and an LED on the trigger signal in frame |
| SR-013 | Shot detection shall miss zero failed shots | Gauge test against 59 deliberately failed shots |
| SR-014 | Shot detection shall cause ≤ 1 false stop per 5,000-cycle run | Count false stops during the 3 validation runs from SR-001 (15,000 cycles) |
| SR-015 | After detecting any fault, the fixture shall not begin the next step of the cycle | Gauge test against 59 faults, ~15 of each type (no fire, partial fire, sensor disagreement, motor fault) |
| SR-016 | The fixture shall notify the study owner within 30 s of a fault | Time the alert for 30 of the injected faults from SR-014, from fault to alert received |
| SR-017 | The fixture's noise at 1 m shall be ≤ 60 dBA, measured against the old fixture's baseline of 100 dBA | Measure using a sound meter at 1 m over 30 cycles |
| SR-018 | The fixture shall press the safety and trigger buttons with ≥ 5 N | Measure using a force gauge under each solenoid pin, 30 presses per solenoid |
| SR-019 | The cycle count shall match an independent count over 10,000 cycles, and shall survive an e-stop and a power loss | Compare the logged count with an independent count across the 3 validation runs (15,000 cycles) |
| SR-020 | The e-stop shall cut power to all actuators within 1.4° of further lever rotation | Press the e-stop 30 times at full arm speed, and measure time until the actuators stop producing force |
| SR-021 | The fixture shall log every cycle (count, time, sensor states, faults) to an exportable csv file | Check the CSV files from the 3 validation runs |
| SR-022 | The fixture parts that touch the device shall last ≥ 600 runs of 5,000 cycles before replacement | Fatigue calculation on the contact parts; measure wear at 0, 5,000, 10,000 and 15,000 cycles during the validation runs and extrapolate |
 
