# The Cancer Imaging Archive (TCIA, NBIA services)

Cohort discovery for public, de-identified cancer imaging: collection, patient, study and DICOM series metadata. **Metadata only**: no pixel data, no segmentation, no image interpretation. Pixel downloads are a separate TCIA service; point the user to it.

## Base URL
```
https://services.cancerimagingarchive.net/nbia-api/services/v1
```

## Auth
None for public collections.

## Endpoints (GET, JSON)

| Need | Endpoint and parameters |
|---|---|
| Collection names | `getCollectionValues` |
| Patients in a collection (includes phantom flag and species) | `getPatient?Collection=<name>` |
| Studies | `getPatientStudy?Collection=...&PatientID=...&StudyInstanceUID=...` |
| Series (the main filterable search) | `getSeries?Collection=...&PatientID=...&StudyInstanceUID=...&Modality=...&BodyPartExamined=...` |
| Facets | `getModalityValues`, `getBodyPartValues`, `getManufacturerValues` (each filterable by `Collection`, `Modality`, `BodyPartExamined`) |
| Full DICOM series metadata (scanner, acquisition, license) | `getSeriesMetaData?SeriesInstanceUID=...` |
| Download size and image count | `getSeriesSize?SeriesInstanceUID=...` |
| Individual slice UIDs | `getSOPInstanceUIDs?SeriesInstanceUID=...` |

## Steps

1. Take the exact collection name from `getCollectionValues` (TCGA collections look like `TCGA-GBM`; others have their own names such as `LIDC-IDRI`); confirm with the user before drilling in.
2. Facet the collection (modality, body part, manufacturer) before committing to it.
3. List patients; drop phantom or QA objects when the user wants human subjects only, and check species when a non-human collection is possible.
4. Walk patient to study to series; note one patient can have several studies and one study many series, and confirm which level the user wants counted.
5. Before recommending a download, report `getSeriesSize`; ask for the user's approval, since DICOM series can be very large.

## Failure modes

- `Collection`, `PatientID`, `Modality` and `BodyPartExamined` are case sensitive and must match TCIA's values: take them from the listing and facet calls.
- Study and series dates are usually shifted to a placeholder (for example 2000-01-01) by de-identification: they are not real acquisition dates.
- License varies by series (typically CC-BY or CC-BY-NC): show the `LicenseName` and `LicenseURI` fields when reuse or redistribution matters.
- Report counts only from calls made; never estimate a patient or series count.
- Shapes above come from the source tool contracts and were not re-run in this build.
