import csv
from pathlib import Path

DEPARTMENT_SCENARIOS = {
    "water": [
        ("high", "Sewage is entering the drinking water pipeline on {street}.", "Residents report sewage contamination in the tap water on {street}."),
        ("high", "No piped water has reached {ward} for {days} days.", "Families in {ward} have gone {days} days without water supply."),
        ("high", "A burst main is flooding homes along {street}.", "Water from a broken supply pipe is flooding houses on {street}."),
        ("medium", "The community borewell pump in {ward} has stopped working.", "Residents cannot use the {ward} borewell because its motor is broken."),
        ("low", "Please publish a reliable tanker schedule for {ward}.", "Residents request a regular water tanker timetable in {ward}."),
        ("medium", "Tap pressure is too low to reach upper floors on {street}.", "Water reaches only the ground floor of buildings on {street}."),
        ("high", "Brown water with a chemical smell is coming from taps on {street}.", "Discoloured, foul-smelling water is being supplied on {street}."),
        ("high", "The water tanker has skipped {ward} for {days} days during the dry spell.", "Families in {ward} have missed their scheduled tanker deliveries for {days} days."),
        ("medium", "The public water tap near {ward} market has been broken for a week.", "A damaged community tap near {ward} market has no usable water."),
        ("low", "Residents need advance notice of planned water shutdowns in {ward}.", "Please inform households in {ward} before scheduled supply interruptions."),
        ("medium", "A leaking valve is wasting water near {street}.", "Water continuously leaks from a supply valve beside {street}."),
        ("high", "Several households on {street} report stomach illness after using the tap supply.", "Residents on {street} became unwell after drinking the supplied water."),
        ("low", "Please repair the water meter reading display in {ward}.", "Residents request maintenance for a faded water meter in {ward}."),
        ("medium", "Overhead water tank overflow is flooding the lane beside {street}.", "Drinking water from the municipal tank is spilling onto {street}."),
        ("high", "Broken water main near {ward} clinic has cut off water to patients.", "Supply pipe failure left the {ward} health centre without tap water."),
    ],
    "roads": [
        ("high", "A deep unmarked pit is open on the footpath at {street}.", "Pedestrians face an uncovered excavation on {street}."),
        ("high", "Large potholes on {street} are causing two-wheelers to skid.", "The damaged surface on {street} has led to repeated vehicle skids."),
        ("medium", "The footpath near {ward} bus stop is blocked by construction debris.", "Pedestrians cannot pass the obstructed walkway at {ward} bus stop."),
        ("high", "Rain has washed away the road surface near {ward} school.", "The road beside {ward} school has collapsed after heavy rain."),
        ("medium", "A storm drain cover is missing beside {street}.", "The cover over a roadside drain on {street} has disappeared."),
        ("low", "Residents request a speed breaker near the {ward} school gate.", "Please install a traffic-calming hump at the school entrance in {ward}."),
        ("medium", "The footpath paving on {street} is broken and uneven.", "Cracked pavement on {street} makes walking difficult."),
        ("high", "A damaged bridge approach is restricting buses entering {ward}.", "Buses cannot safely use the broken bridge access road in {ward}."),
        ("medium", "Street vendors and parked vehicles block the walkway on {street}.", "Pedestrians are forced into traffic because {street} footpath is obstructed."),
        ("low", "Please repaint the faded pedestrian crossing near {ward} market.", "Residents request fresh zebra-crossing markings by {ward} market."),
        ("high", "A roadside retaining wall is leaning toward homes on {street}.", "The unstable road wall beside {street} appears close to collapse."),
        ("medium", "Rainwater remains on the uneven carriageway at {street}.", "Poor road grading leaves standing rainwater along {street}."),
        ("low", "Please install warning signage before the sharp curve on {street}.", "Residents request a caution board and road markings on {street}."),
        ("medium", "Loose gravel on the newly patched road at {street} causes skidding.", "Uncompacted tarmac and potholes remain on the carriageway in {ward}."),
        ("low", "Please construct a speed hump near the residential lane on {street}.", "Families request a pedestrian crossing and traffic-calming speed breaker on {street}."),
    ],
    "electricity": [
        ("high", "A low-hanging live wire is sparking beside {street}.", "Residents saw an exposed electrical cable spark at head height on {street}."),
        ("high", "Power has been cut in {ward} for {days} days.", "Households in {ward} have had no electricity for {days} days."),
        ("medium", "The street lights on {street} have been out for a week.", "Street lamps along {street} are not working after dark."),
        ("medium", "A transformer near {ward} market is making loud bursts and shutting off.", "The {ward} market transformer repeatedly trips with a loud noise."),
        ("low", "Please add a street lamp at the dark corner of {street}.", "Residents request a new light at the unlit corner on {street}."),
        ("high", "A storm-damaged electric pole is leaning over {street}.", "The power pole beside {street} tilted after the storm and may fall."),
        ("medium", "Voltage drops repeatedly damage appliances on {street}.", "Homes on {street} experience frequent low-voltage supply."),
        ("high", "A fallen power cable is blocking the entrance to {ward} school.", "An electric cable has fallen across the school approach in {ward}."),
        ("medium", "The electricity meter box in {ward} community hall is broken.", "Residents report a damaged meter panel at the {ward} hall."),
        ("low", "Please notify residents in {ward} before planned maintenance outages.", "Households in {ward} request advance notice of scheduled power cuts."),
        ("high", "Sparks are coming from the junction box outside homes on {street}.", "The electrical connection box on {street} is sparking near residences."),
        ("medium", "The street lights on {street} switch off every evening.", "Lamps on {street} fail soon after being switched on."),
        ("low", "Please replace the dim street lamp bulbs along {street}.", "Residents request brighter LED street lights at the dark junction on {street}."),
        ("medium", "Frequent power fluctuations are tripping motors in {ward}.", "Unstable voltage and transformer noise disrupt electricity supply in {ward}."),
        ("high", "An electric feeder pillar door is broken open on {street}.", "Exposed high-voltage electrical cables inside the box pose a shock hazard on {street}."),
    ],
    "sanitation": [
        ("high", "Household garbage has not been collected on {street} for {days} days.", "Waste bins on {street} have overflowed after {days} days without collection."),
        ("high", "A blocked drain is spilling wastewater across {street}.", "Sewage is overflowing from the clogged roadside drain on {street}."),
        ("medium", "The public toilet in {ward} market has been locked for a week.", "Visitors cannot use the closed public restroom at {ward} market."),
        ("high", "Mosquitoes are breeding in standing water near homes in {ward}.", "Stagnant water beside residences in {ward} is attracting mosquitoes."),
        ("low", "Please publish a fixed waste collection time for {ward}.", "Residents ask for a predictable garbage pickup schedule in {ward}."),
        ("medium", "The community bin near {street} is broken and leaking waste.", "A damaged waste container is spilling rubbish beside {street}."),
        ("high", "Construction waste has blocked the storm drain on {street}.", "Building debris is preventing rainwater from draining along {street}."),
        ("medium", "No street cleaning has taken place around {ward} market this week.", "The lanes near {ward} market have not been swept for several days."),
        ("low", "Please install a covered community bin near {ward} bus stop.", "Residents request a lidded garbage bin beside the {ward} bus stop."),
        ("high", "Open sewage is flowing beside the homes on {street}.", "Raw wastewater runs along the residential lane at {street}."),
        ("medium", "The garbage vehicle regularly skips the end of {street}.", "Waste pickup misses several houses at the far end of {street}."),
        ("high", "A drain blockage is causing foul water to enter homes on {street}.", "Homes on {street} are flooded by wastewater from a blocked drain."),
        ("medium", "Clogged storm drains on {street} smell of stagnant sewage.", "Overflowing wastewater from blocked sanitation drains pools along {street}."),
        ("low", "Please arrange weekly fogging for mosquito control in {ward}.", "Residents request routine sanitation spraying around {ward}."),
        ("high", "Dead animal waste has not been cleared from {street} for days.", "Uncollected organic waste is causing severe foul odour near homes on {street}."),
    ],
    "health": [
        ("high", "The primary health centre in {ward} has no doctor on night duty.", "Patients at the {ward} clinic cannot see a doctor after evening hours."),
        ("medium", "The {ward} health post has run out of blood pressure medicine.", "Blood pressure tablets are unavailable at the {ward} clinic."),
        ("high", "Several dengue cases have been reported near {street} this week.", "Residents on {street} report a cluster of suspected dengue infections."),
        ("high", "An emergency ambulance did not arrive at {street} in time.", "A patient on {street} waited for an ambulance during a medical emergency."),
        ("low", "Please arrange a weekly health screening camp in {ward}.", "Elderly residents request a regular check-up camp in {ward}."),
        ("medium", "The vaccination room at {ward} clinic is closed during posted hours.", "Residents found the {ward} immunisation room shut at its advertised time."),
        ("high", "The oxygen supply at {ward} health centre is not working.", "Patients at {ward} clinic cannot access the non-functioning oxygen equipment."),
        ("medium", "Essential diabetes medicine has been unavailable for a week in {ward}.", "The {ward} health centre has had no diabetes tablets for seven days."),
        ("low", "Please display the updated doctor schedule at {ward} clinic.", "Patients request clear visiting hours for doctors at the {ward} centre."),
        ("high", "A child with breathing difficulty was turned away from the {ward} clinic.", "The {ward} health centre refused urgent care to a child struggling to breathe."),
        ("medium", "The maternity clinic in {ward} has no working examination light.", "A broken examination lamp is affecting maternity check-ups in {ward}."),
        ("high", "Uncollected medical waste is left outside the clinic on {street}.", "Medical waste has been dumped outside the health centre on {street}."),
        ("low", "Please publish vaccination camp dates for the {ward} health centre.", "Parents request advance clinic schedules for child immunisation in {ward}."),
        ("medium", "The blood testing lab at {ward} clinic lacks basic reagents.", "Patients cannot get routine diagnostic tests at the {ward} health post."),
        ("high", "A pregnant woman in {ward} could not get emergency transport.", "The municipal ambulance helpline failed to dispatch a vehicle to {ward}."),
    ],
    "police": [
        ("high", "Illegal parking blocks the ambulance entrance at the {ward} clinic.", "Vehicles parked illegally obstruct emergency access to the {ward} health centre."),
        ("medium", "Motorcycles race noisily along {street} late at night.", "Residents report dangerous late-night racing on {street}."),
        ("high", "A repeat theft has been reported near {ward} bus stand.", "Residents near the {ward} bus terminal report several recent thefts."),
        ("low", "Please arrange traffic officers near {ward} school at dismissal time.", "Parents request traffic management outside the {ward} school gate."),
        ("medium", "Loudspeakers continue late at night near homes on {street}.", "Residents on {street} report repeated late-night noise disturbances."),
        ("high", "A group is threatening pedestrians near {ward} market after dark.", "People feel unsafe because of recurring threats near {ward} market."),
        ("medium", "Vehicles ignore the one-way rule on {street} every morning.", "Drivers repeatedly travel the wrong way along {street}."),
        ("high", "A missing person report from {ward} has not received a response.", "Residents say their missing-person complaint in {ward} remains unattended."),
        ("low", "Please provide a neighborhood police contact for {ward}.", "Residents request the local police station contact details for {ward}."),
        ("medium", "Heavy vehicles speed past the school on {street}.", "Large vehicles drive too fast beside the school on {street}."),
        ("high", "A street fight near {ward} bus stand has left people injured.", "People were injured during a violent incident at {ward} bus stand."),
        ("medium", "Repeated shop break-ins are reported on {street}.", "Shop owners along {street} report multiple nighttime break-ins."),
        ("low", "Please increase evening police patrols around {ward} park.", "Residents request routine beat constable visits near {ward} park."),
        ("medium", "Unauthorized parking on {street} narrows the lane and blocks emergency vehicles.", "Illegally parked vans obstruct traffic and create safety risks on {street}."),
        ("high", "Snatching incidents have occurred twice this week near {street}.", "Pedestrians on {street} report chain-snatching and ask for urgent police action."),
    ],
}

MULTILINGUAL_VARIANTS = {
    ("water", 0): {
        "Tamil": "குடிநீர் குழாயில் கழிவுநீர் கலப்பதால் எங்கள் பகுதியில் உள்ளவர்கள் மாசடைந்த தண்ணீரைப் பெறுகின்றனர்.",
        "Hindi": "पीने के पानी की पाइप में सीवेज मिल रहा है और हमारे इलाके के लोगों को दूषित पानी मिल रहा है।",
        "Telugu": "తాగునీటి పైపులో మురుగునీరు కలుస్తోంది, మా ప్రాంత ప్రజలకు కలుషితమైన నీరు వస్తోంది.",
    },
    ("roads", 0): {
        "Tamil": "எங்கள் தெருவின் நடைபாதையில் ஆழமான திறந்த குழி உள்ளது; பாதசாரிகளுக்கு ஆபத்து.",
        "Hindi": "हमारी गली के फुटपाथ पर एक गहरा खुला गड्ढा है, जिससे पैदल चलने वालों को खतरा है।",
        "Telugu": "మా వీధి ఫుట్‌పాత్‌పై లోతైన తెరిచిన గుంత ఉంది, పాదచారులకు ప్రమాదం.",
    },
    ("electricity", 0): {
        "Tamil": "எங்கள் தெருவில் தாழ்வாக தொங்கும் மின்கம்பி தீப்பொறி விடுகிறது.",
        "Hindi": "हमारी सड़क पर नीचे लटकता बिजली का तार चिंगारी छोड़ रहा है।",
        "Telugu": "మా వీధిలో తక్కువ ఎత్తులో వేలాడుతున్న విద్యుత్ తీగ నిప్పురవ్వలు వెదజల్లుతోంది.",
    },
    ("sanitation", 0): {
        "Tamil": "எங்கள் தெருவில் பல நாட்களாக வீட்டு குப்பை சேகரிக்கப்படவில்லை; குப்பைத்தொட்டிகள் நிரம்பி வழிகின்றன.",
        "Hindi": "हमारी गली में कई दिनों से घरेलू कचरा नहीं उठाया गया है और कूड़ेदान भरकर बाहर फैल रहे हैं।",
        "Telugu": "మా వీధిలో చాలా రోజులుగా ఇంటి చెత్త సేకరించలేదు, చెత్తబుట్టలు నిండిపోయి బయటకు పొంగుతున్నాయి.",
    },
    ("health", 0): {
        "Tamil": "எங்கள் பகுதி ஆரம்ப சுகாதார நிலையத்தில் இரவு பணிக்கு மருத்துவர் இல்லை.",
        "Hindi": "हमारे इलाके के प्राथमिक स्वास्थ्य केंद्र में रात की ड्यूटी के लिए डॉक्टर नहीं है।",
        "Telugu": "మా ప్రాంతంలోని ప్రాథమిక ఆరోగ్య కేంద్రంలో రాత్రి డ్యూటీకి డాక్టర్ లేరు.",
    },
    ("police", 0): {
        "Tamil": "சட்டவிரோதமாக நிறுத்தப்பட்ட வாகனங்கள் மருத்துவமனை ஆம்புலன்ஸ் நுழைவாயிலைத் தடுக்கின்றன.",
        "Hindi": "अवैध रूप से खड़े वाहन अस्पताल के एम्बुलेंस प्रवेश द्वार को रोक रहे हैं।",
        "Telugu": "అక్రమంగా నిలిపిన వాహనాలు ఆసుపత్రి అంబులెన్స్ ప్రవేశ ద్వారాన్ని అడ్డుకుంటున్నాయి.",
    },
    ("water", 1): {
        "Tamil": "எங்கள் பகுதியில் பல நாட்களாக குழாய் மூலம் குடிநீர் வரவில்லை.",
        "Hindi": "हमारे इलाके में कई दिनों से पाइप से पानी की आपूर्ति नहीं हुई है।",
        "Telugu": "మా ప్రాంతానికి చాలా రోజులుగా పైపుల ద్వారా తాగునీరు రావడం లేదు.",
    },
    ("roads", 1): {
        "Tamil": "எங்கள் தெருவில் பெரிய சாலைப் பள்ளங்களால் இருசக்கர வாகனங்கள் சறுக்குகின்றன.",
        "Hindi": "हमारी सड़क के बड़े गड्ढों के कारण दोपहिया वाहन फिसल रहे हैं।",
        "Telugu": "మా వీధిలో పెద్ద రోడ్డు గుంతల వల్ల ద్విచక్ర వాహనాలు జారిపోతున్నాయి.",
    },
    ("electricity", 1): {
        "Tamil": "எங்கள் பகுதியில் பல நாட்களாக மின்சாரம் இல்லை.",
        "Hindi": "हमारे इलाके में कई दिनों से बिजली नहीं है।",
        "Telugu": "మా ప్రాంతంలో చాలా రోజులుగా విద్యుత్ సరఫరా లేదు.",
    },
    ("sanitation", 2): {
        "Tamil": "எங்கள் பகுதியில் உள்ள பொதுக் கழிப்பறை ஒரு வாரமாக பூட்டப்பட்டுள்ளது.",
        "Hindi": "हमारे इलाके का सार्वजनिक शौचालय एक सप्ताह से बंद है।",
        "Telugu": "మా ప్రాంతంలోని ప్రజా మరుగుదొడ్డి ఒక వారం నుంచి మూసి ఉంది.",
    },
    ("health", 2): {
        "Tamil": "இந்த வாரம் எங்கள் தெருவுக்கு அருகில் பலருக்கு டெங்கு அறிகுறிகள் ஏற்பட்டுள்ளன.",
        "Hindi": "इस सप्ताह हमारी गली के पास कई लोगों में डेंगू के लक्षण दिखे हैं।",
        "Telugu": "ఈ వారం మా వీధి దగ్గర చాలా మందిలో డెంగ్యూ లక్షణాలు కనిపించాయి.",
    },
    ("police", 2): {
        "Tamil": "எங்கள் பகுதியில் சமீபத்தில் மீண்டும் மீண்டும் திருட்டுகள் நடந்துள்ளன.",
        "Hindi": "हमारे इलाके में हाल ही में बार-बार चोरी की घटनाएं हुई हैं।",
        "Telugu": "మా ప్రాంతంలో ఇటీవల మళ్లీ మళ్లీ దొంగతనాలు జరిగాయి.",
    },
}

WARDS = ("Anna Nagar", "T. Nagar", "Mylapore", "Adyar", "Velachery", "Egmore")
STREETS = ("Gandhi Road", "Anna Street", "Nehru Lane", "Periyar Nagar", "Bharathi Street", "Lake View Road")


def build_records():
    records = []
    for department_index, (department, scenarios) in enumerate(DEPARTMENT_SCENARIOS.items()):
        low_scenarios = [
            index for index, (urgency, _, _) in enumerate(scenarios)
            if urgency == "low"
        ]
        if len(low_scenarios) < 2:
            raise ValueError(f"{department} needs low-priority cases in train and evaluation splits.")
        test_scenarios = {low_scenarios[0]} if department_index < 3 else set()
        validation_scenarios = set() if department_index < 3 else {low_scenarios[0]}
        for scenario_index in range(len(scenarios)):
            if scenario_index in test_scenarios or scenario_index in validation_scenarios:
                continue
            if len(test_scenarios) < 2:
                test_scenarios.add(scenario_index)
            elif len(validation_scenarios) < 2:
                validation_scenarios.add(scenario_index)

        for scenario_index, (urgency, first, second) in enumerate(scenarios):
            split = (
                "test" if scenario_index in test_scenarios
                else "validation" if scenario_index in validation_scenarios
                else "train"
            )
            ward = WARDS[(scenario_index + len(records)) % len(WARDS)]
            street = STREETS[(scenario_index * 3 + len(records)) % len(STREETS)]
            values = {"ward": ward, "street": street, "days": scenario_index % 5 + 2}
            examples = (
                first.format(**values),
                second.format(**values),
                f"Residents report that {first[0].lower() + first[1:].format(**values)}",
                f"Please investigate: {second.format(**values)}",
            )
            group_id = f"{department}-{scenario_index + 1:02d}"
            for variant, text in enumerate(examples):
                records.append(
                    {
                        "id": f"SYN-{department.upper()}-{scenario_index + 1:02d}-{variant + 1}",
                        "text": text,
                        "department": department,
                        "urgency": urgency,
                        "language": "English",
                        "ward": ward,
                        "split": split,
                        "duplicate_group": group_id,
                        "duplicate_of": "" if variant == 0 else f"SYN-{department.upper()}-{scenario_index + 1:02d}-1",
                    }
                )
            for language, text in MULTILINGUAL_VARIANTS.get(
                (department, scenario_index), {}
            ).items():
                records.append(
                    {
                        "id": f"SYN-{department.upper()}-{scenario_index + 1:02d}-{language.upper()}",
                        "text": text,
                        "department": department,
                        "urgency": urgency,
                        "language": language,
                        "ward": ward,
                        "split": split,
                        "duplicate_group": group_id,
                        "duplicate_of": f"SYN-{department.upper()}-{scenario_index + 1:02d}-1",
                    }
                )
    return records


def write_dataset(path=None):
    output = Path(path) if path else Path(__file__).resolve().parents[1] / "data" / "synthetic_petitions.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    records = build_records()
    fieldnames = records[0].keys()
    for destination, selected in [
        (output, records),
        *[
            (output.parent / "splits" / f"{split}.csv",
             [record for record in records if record["split"] == split])
            for split in ("train", "validation", "test")
        ],
    ]:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(selected)
    return output, records


if __name__ == "__main__":
    path, records = write_dataset()
    print(f"Wrote {len(records)} synthetic petitions to {path}")
