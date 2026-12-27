# Lists and scheme records shown on the public pages. Edit freely.
# To add a scheme: copy the PMFBY record below, change the facts and sources.

STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
]

UNION_TERRITORIES = [
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]

# Starter list, NOT complete. Verify against the official Bihar directory.
DEPARTMENTS = {
    "Bihar": [
        "Agriculture Department",
        "BC and EBC Welfare Department",
        "Building Construction Department",
        "Cabinet Secretariat Department",
        "Cooperative Department",
        "Disaster Management Department",
        "General Administration Department",
        "Home Department",
        "Industry Department",
        "Information and Public Relations Department",
        "Law Department",
        "Minor Water Resources Department",
        "Minority Welfare Department",
        "Panchayati Raj Department",
        "Parliamentary Affairs Department",
        "Planning and Development Department",
        "Vigilance Department",
    ],
}

SCHEMES = {
    "pm-fasal-bima-yojana-bihar": {
        "state": "Bihar",
        "departments": ["Agriculture Department", "Cooperative Department"],
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY) in Bihar",
        "name_hi": "प्रधानमंत्री फसल बीमा योजना (बिहार)",
        "status": "Applications open (as reported). Last date reported: 15 January 2027",
        "last_checked": "2026-12-12",
        "apply_url": "https://pmfby.gov.in",
        "verification": (
            "Facts below come from news reports and explainer sites. The official Bihar "
            "notification was not opened, so every item still needs to be checked against "
            "an official source before publishing."
        ),
        "summary": (
            "From the Rabi 2026-27 season Bihar is implementing the Pradhan Mantri Fasal Bima "
            "Yojana, replacing the Bihar State Crop Assistance Scheme. Farmers pay a small premium "
            "and get insurance cover against crop loss from natural calamities, pests and diseases."
        ),
        "quick": [
            "Who: Raiyat and non-Raiyat farmers growing notified crops (loanee and non-loanee)",
            "Gives: Cover against crop loss from natural calamities, pests and diseases",
            "Farmer pays: 1.5% of sum insured for rabi food crops and oilseeds; 5% for commercial and horticultural crops",
            "Apply: 15 Nov 2026 to 15 Jan 2027 (as reported)",
            "Where: Bank, PACS, Vasudha Kendra (CSC) or online at pmfby.gov.in",
        ],
        "eligibility": [
            "Raiyat farmers (landowners) and non-Raiyat farmers (cultivators without ownership rights) can both benefit. (reported)",
            "Farmers with a Kisan Credit Card (KCC) loan are enrolled through their bank. (reported)",
            "Non-loanee Raiyat farmers can join voluntarily. (reported)",
            "Season: Rabi 2026-27.",
            "Crops: 18 crops including wheat, maize, pulses, oilseeds and vegetables, plus five horticultural crops such as mango, litchi, banana, jackfruit and guava. The full notified list is not confirmed.",
        ],
        "benefits": [
            "Financial protection against crop loss caused by natural calamities, pests and diseases.",
            "Insurance benefit equal to the cost of cultivation for eligible crop damage, as per the scheme provisions. (as reported)",
            "No maximum limit on the area of land that can be insured. (reported)",
            "The government pays the rest of the premium; the farmer pays a capped share.",
            "Replaces the Bihar State Crop Assistance Scheme (Bihar Rajya Fasal Sahayata Yojana) from Rabi 2026-27.",
        ],
        "premium": [
            ["Rabi food crops and oilseeds (wheat, maize, pulses, oilseeds)", "1.5% of the insured amount"],
            ["Commercial and horticultural crops", "5% of the insured amount, or the insurer's rate if that is lower (as reported)"],
        ],
        "dates": [
            ["Cabinet decision announced", "9 June 2026"],
            ["State-level crop insurance coordination committee formed", "21 July 2026"],
            ["Applications open", "15 November 2026"],
            ["Last date to apply in Bihar (as reported)", "15 January 2027"],
            ["Season", "Rabi 2026-27"],
        ],
        "how_to_apply": [
            "KCC loanee farmers: get insurance directly through your bank branch.",
            "Non-loanee Raiyat farmers: apply through a bank, a Primary Agricultural Credit Society (PACS) or a Vasudha Kendra (Common Service Centre).",
            "Online: apply yourself on the National Crop Insurance Portal (pmfby.gov.in) or the Krishi Rakshak Portal.",
            "KCC holders and non-loanee Raiyat farmers must first register on AgriStack and get a Farmer ID. (reported)",
            "Non-Raiyat farmers: submit a self-declaration countersigned by a Krishi Salahkar or Ward Member.",
            "Pay your share of the premium before the last date.",
        ],
        "documents": [
            "Non-Raiyat farmers: self-declaration with crop name, area, Khata number and Khesra number, countersigned by a Krishi Salahkar or Ward Member. (reported)",
            "AgriStack Farmer ID for KCC holders and non-loanee Raiyat farmers. (reported)",
            "Commonly asked, NOT confirmed for Bihar: Aadhaar, bank account details, land records. Ask your bank or CSC for the exact list.",
        ],
        "districts": {
            "ICICI Lombard General Insurance (21 districts of North Bihar)": [
                "East Champaran", "West Champaran", "Gopalganj", "Siwan", "Saran", "Sitamarhi",
                "Sheohar", "Darbhanga", "Vaishali", "Samastipur", "Madhubani", "Begusarai",
                "Khagaria", "Muzaffarpur", "Kishanganj", "Araria", "Purnia", "Katihar",
                "Madhepura", "Saharsa", "Supaul",
            ],
            "Agriculture Insurance Company of India (17 districts of South Bihar)": [
                "Nalanda", "Nawada", "Sheikhpura", "Lakhisarai", "Munger", "Jamui", "Gaya",
                "Bhagalpur", "Banka", "Patna", "Bhojpur", "Buxar", "Kaimur", "Rohtas",
                "Jehanabad", "Arwal", "Aurangabad",
            ],
        },
        "not_confirmed": [
            "Whether Bihar's official notification gives the same dates as the news reports (15 Nov 2026 to 15 Jan 2027). Many other states close on 31 December.",
            "The notified crop list and the sum insured per hectare for each crop in Bihar.",
            "How the payout is calculated. One report says the cost of cultivation.",
            "The complete list of documents for Bihar.",
            "Loss reporting: PMFBY explainers say localised losses must be reported within 72 hours, and give helpline 14447. Confirm on pmfby.gov.in.",
            "Which Bihar department runs the scheme. The Cooperation Minister reviewed the rollout, so it may sit under the Cooperative Department.",
        ],
        "sources": [
            {"title": "Bihar Government cabinet decisions PDF, 12 Jun 2026 (mentions re-implementation from Rabi 2026-27; only a short extract was read)",
             "url": "https://betastate.bihar.gov.in/file_2/FileUpload/2026/Jun/12-Jun-2026/32/DyPage/e4217f60-00c9-44c9-b3fe-eca3c2275599.pdf",
             "kind": "Official (partly read)"},
            {"title": "PIB backgrounder on PMFBY, Aug 2026 (national scheme; not opened in full)",
             "url": "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc_9737_20260830_09583001.pdf",
             "kind": "Official (partly read)"},
            {"title": "PMFBY national portal: apply online, state notifications",
             "url": "https://pmfby.gov.in", "kind": "Official portal (not opened)"},
            {"title": "Indian Masterminds, 14 Nov 2026: Bihar to implement PMFBY from Rabi 2026-27",
             "url": "https://indianmasterminds.com/news/bihar-pm-fasal-bima-yojana-rabi-2026-27-application-date-250314/",
             "kind": "News report"},
            {"title": "Amar Ujala, 28 Sep 2026: minister reviews PMFBY rollout (Hindi)",
             "url": "https://www.amarujala.com/bihar/patna/pm-crop-insurance-scheme-to-begin-in-bihar-from-rabi-2026-applications-from-november-15-2026-09-28",
             "kind": "News report"},
            {"title": "UNI, 14 Nov 2026: Bihar to implement PMFBY from Rabi 2026-27",
             "url": "https://www.uniindia.com/east-india/agriculture-bihar-pmfby-minister/245349",
             "kind": "News report"},
            {"title": "BiharHelp: cabinet approval date and background",
             "url": "https://biharhelp.in/bihar-pm-fasal-bima-yojana/", "kind": "Information site"},
            {"title": "Katyayani Organics: PMFBY 2026 explainer (72-hour rule, helpline 14447)",
             "url": "https://www.katyayaniorganics.com/blog/pm-fasal-bima-yojana-eligibility-benefits-and-how-to-apply",
             "kind": "Company blog"},
        ],
    }
}


# ---------------- Marketplace settings (change here) ----------------
FEE_RUPEES = 200          # guidance fee, charged only after the applicant confirms the task is done
GUIDE_PERCENT = 70        # share of the fee that goes to the Guide; the rest is the platform's

DISTRICTS = sorted([
    "Araria", "Arwal", "Aurangabad", "Banka", "Begusarai", "Bhagalpur", "Bhojpur", "Buxar",
    "Darbhanga", "East Champaran", "Gaya", "Gopalganj", "Jamui", "Jehanabad", "Kaimur",
    "Katihar", "Khagaria", "Kishanganj", "Lakhisarai", "Madhepura", "Madhubani", "Munger",
    "Muzaffarpur", "Nalanda", "Nawada", "Patna", "Purnia", "Rohtas", "Saharsa", "Samastipur",
    "Saran", "Sheikhpura", "Sheohar", "Sitamarhi", "Siwan", "Supaul", "Vaishali", "West Champaran",
])
