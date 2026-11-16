// Travel depth gauges for the Part A rig (Gateron LP Magnetic Jade, no keycap).
//
// Each gauge sits on the switch's top cover. Its centre plunger pushes the stem down
// by exactly `travel` mm when the shoulder touches the cover. Print one set, then
// measure each plunger with calipers and log the measured depth, not the label.
//
// Print: PLA/PETG, 0.12 mm layers, 100% infill. The set is laid out top-face-down,
// so the plunger points up and no supports are needed.

// MEASURE THIS FIRST: height of the stem's highest point above the cover top,
// switch at rest (caliper depth rod). The spec drawing doesn't give it directly.
stem_protrusion = 1.2;

travels = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.3];

body_d    = 12.0;  // shoulder that rests on the cover (cover top is 14.6 sq)
body_h    = 4.0;
plunger_d = 5.0;   // must pass the Ø5.7 opening around the stem
spacing   = 15;

$fn = 64;

module gauge(travel) {
    // plunger reaches `reach` below the shoulder plane; negative = recessed pocket
    reach = travel - stem_protrusion;
    difference() {
        union() {
            cylinder(d = body_d, h = body_h);
            if (reach > 0)
                translate([0, 0, -reach]) cylinder(d = plunger_d, h = reach + 0.01);
        }
        if (reach < 0)
            translate([0, 0, -0.01]) cylinder(d = plunger_d + 1.0, h = -reach + 0.01);
        // engraved label on the top face
        translate([0, 0, body_h - 0.6])
            linear_extrude(0.61)
                text(str(travel), size = 3.2, halign = "center", valign = "center");
    }
}

for (i = [0 : len(travels) - 1])
    translate([(i % 4) * spacing, -floor(i / 4) * spacing, body_h])
        rotate([180, 0, 0]) gauge(travels[i]);
