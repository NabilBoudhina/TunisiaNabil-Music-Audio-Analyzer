from backend.dataset_quality import annotation_quality_report


def sample(id, digest, start, end, family, label='Oud', annotator='Researcher', source='expert-reviewed'):
    return {'id': id, 'file_sha256': digest, 'start_s': start, 'end_s': end,
            'instrument_family': family, 'instrument_label': label,
            'annotator': annotator, 'annotation_source': source}


def test_quality_report_flags_missing_metadata_and_pending_review():
    rows = [sample(1, 'a', 0, 2, 'strings_plucked', label='', annotator='')]
    report = annotation_quality_report(rows)
    assert report['annotation_count'] == 1
    assert report['review_status_counts']['pending'] == 1
    assert {f['flag'] for f in report['quality_flags']} >= {
        'missing_annotator', 'missing_instrument_label', 'awaiting_review'
    }


def test_quality_report_detects_duplicate_and_conflicting_overlap_without_adjudicating():
    rows = [
        sample(1, 'same-file', 0, 3, 'strings_plucked'),
        sample(2, 'same-file', 0, 3, 'strings_plucked', annotator='Reviewer B'),
        sample(3, 'same-file', 2, 4, 'percussion', label='Darbuka'),
    ]
    report = annotation_quality_report(rows, [{'annotation_id': 1, 'status': 'accepted'}])
    assert len(report['exact_duplicate_segments']) == 1
    assert report['exact_duplicate_segments'][0]['conflicting_labels'] is False
    assert len(report['overlapping_different_family_pairs']) == 2
    assert report['review_status_counts']['accepted'] == 1
    assert 'May be valid polyphony' in report['overlapping_different_family_pairs'][0]['note']


def test_quality_report_counts_review_statuses_and_families():
    rows = [sample(1, 'a', 0, 1, 'voice'), sample(2, 'b', 0, 1, 'percussion')]
    reviews = [{'annotation_id': 1, 'status': 'accepted'}, {'annotation_id': 2, 'status': 'rejected'}]
    report = annotation_quality_report(rows, reviews)
    assert report['reviewed_count'] == 2
    assert report['review_status_counts'] == {'accepted': 1, 'pending': 0, 'rejected': 1}
    assert report['family_counts'] == {'percussion': 1, 'voice': 1}
