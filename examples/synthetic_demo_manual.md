# Centrifugal Slurry Pump Model P-101 — Technical & Safety Manual
**Notice: Fictional demonstration data for PlantSathi AI testing only.**

## Page 1: Equipment Overview and Technical Specifications
- **Equipment Tag:** P-101
- **Equipment Type:** Heavy-Duty Single-Stage Centrifugal Slurry Pump
- **Department:** Mineral Processing & Slurry Transport (Plant Unit 4)
- **Manufacturer:** Synthetic Dynamics Engineering Corp.
- **Operating Speed:** 1450 RPM
- **Design Flow Rate:** 450 m³/h
- **Maximum Discharge Head:** 65 meters
- **Operating Temperature Range:** -10°C to +85°C
- **Impeller Diameter:** 380 mm (Closed Vane High-Chrome Alloy)
- **Casing Material:** ASTM A532 Class III Type A (Hardness >= 650 HB)
- **Motor Rating:** 110 kW, 3-Phase, 415 V, 50 Hz, TEFC IP66

---

## Page 2: Standard Operating Procedure (SOP-P101-01) — Start-up and Shut-down
### 1. Pre-Start Inspection Checklist
1. Verify oil level in the bearing housing sight glass is centered between min and max markings.
2. Confirm seal flush water supply pressure is established at a minimum of 1.5 bar above pump casing pressure.
3. Manually rotate the shaft coupling 360 degrees to verify no mechanical binding or internal rubbing.
4. Ensure all personal protective equipment (PPE) including safety goggles, steel-toe boots, and hearing protection is worn.

### 2. Pump Start-up Sequence
1. Fully open suction isolation valve (V-101A). NEVER throttle or restrict the suction valve during start-up.
2. Crack open discharge regulation valve (V-101B) to approximately 10% open position.
3. Energize primary drive motor from local control station (LCS-101).
4. Monitor discharge pressure gauge (PI-101) to verify steady pressure rise to 5.8 bar within 8 seconds.
5. Gradually ramp discharge valve (V-101B) to target operational flow rate over a 60-second window.

### 3. Normal Shut-down Procedure
1. Slowly close discharge valve (V-101B) over 30 seconds to prevent hydraulic water hammer.
2. De-energize motor via Stop pushbutton at LCS-101.
3. Allow pump to decelerate to complete standstill.
4. Maintain seal water supply for 5 minutes post-shutdown before closing seal line valve (SV-101).

---

## Page 3: Preventative Maintenance & Lubrication Schedule
### 1. Lubrication Specifications
- **Bearing Lubricant:** ISO VG 68 Synthetic Industrial Gear & Bearing Oil.
- **Sump Capacity:** 2.4 Liters.
- **Initial Oil Change Interval:** 250 operational hours post-commissioning.
- **Routine Oil Change Interval:** Every 2,000 operational hours or 6 calendar months, whichever occurs first.

### 2. Mechanical Seal Inspection
- **Seal Type:** Balanced Cartridge Mechanical Seal with Silicon Carbide vs Silicon Carbide faces.
- **Barrier Fluid:** Clean potable plant water at 2.5 bar regulated pressure.
- **Leakage Threshold:** Normal leakage is 0 to 5 drops per minute. Leakage exceeding 15 drops per minute indicates imminent secondary O-ring or face degradation and mandates planned replacement within 48 operating hours.

---

## Page 4: Synthetic Troubleshooting Matrix & Error Diagnoses
### 1. Fault Code E-101: Excessive Bearing Temperature (> 82°C)
- **Probable Root Causes:**
  1. Excessive or degraded lubricant in bearing cavity.
  2. Shaft misalignment between motor and pump coupling exceeding 0.05 mm radial runout.
  3. Continuous operation below minimum continuous stable flow (MCSF = 120 m³/h).
- **Corrective Action Protocol:**
  1. Verify temperature using calibrated infrared pyrometer.
  2. Inspect oil level; drain excess if overfilled.
  3. If temperature exceeds 90°C, execute immediate controlled shutdown and notify maintenance supervisor.

### 2. Fault Code E-102: Severe Casing Vibration (> 7.1 mm/s RMS)
- **Probable Root Causes:**
  1. Suction cavitation caused by clogged suction strainer (STR-101).
  2. Slurry solids buildup or uneven wear on impeller vanes causing dynamic rotor unbalance.
  3. Loose foundation hold-down anchor bolts.
- **Corrective Action Protocol:**
  1. Check suction pressure gauge PI-101S. If suction pressure is below -0.3 bar, isolate pump and clean strainer STR-101.
  2. Inspect impeller clearance and check dynamic balance.
  3. Torque foundation bolts to 240 Nm using calibrated torque wrench.

### 3. Fault Code E-103: Rapid Discharge Pressure Drop (< 3.2 bar)
- **Probable Root Causes:**
  1. Air or gas entrainment in slurry feed tank.
  2. Impeller wear ring clearance opened beyond 1.5 mm limit.
- **Corrective Action Protocol:**
  1. Vent pump casing via top air vent cock (AV-101).
  2. Inspect wear ring clearances during scheduled maintenance.

---

## Page 5: Critical Safety and Lockout/Tagout (LOTO) Regulations
**HAZARD WARNING:**
- Pump P-101 transports abrasive slurry containing suspended particulate solids. High pressure slurry spray can cause catastrophic skin piercing and optical trauma.
- **MANDATORY SAFETY RULE:** Never loosen casing bolts, drain plugs, or mechanical seal piping while pump is under hydraulic pressure.
- **LOTO ISOLATION SEQUENCE:**
  1. Disconnect 415V electrical power at breaker MCC-04-B02 and apply personal lockout padlock with red danger tag.
  2. Close suction valve V-101A and discharge valve V-101B; install chain locks on handwheels.
  3. Open casing drain valve DV-101 to verify zero hydraulic pressure before removing casing cover.
  4. Always obtain a Signed Confined Space & Hot Work Permit from the Shift Safety Officer prior to torching or grinding operations.
