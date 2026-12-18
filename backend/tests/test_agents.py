"""Agent, orchestrator and knowledge-layer tests."""

from __future__ import annotations

import hashlib

import pytest

from app.agents import lexicon, offline_engine
from app.agents.orchestrator import pipeline_description, run_analysis
from app.agents.provider import OfflineProvider, extract_json, get_provider
from app.db.models.analysis import Analysis, AnalysisStatus, ClaimType
from app.db.models.content import Document, SourceKind
from app.knowledge.embeddings import cosine_similarity, embed, jaccard_overlap
from app.knowledge.rag import retrieve


@pytest.fixture
def analysis_factory(db):
    created: list[str] = []

    def make(text: str, title: str = "Test") -> Analysis:
        document = Document(
            raw_text=text,
            normalized_text=text,
            source_kind=SourceKind.PASTED_TEXT,
            char_count=len(text),
            word_count=len(text.split()),
            content_hash=hashlib.sha256(text.encode()).hexdigest(),
        )
        db.add(document)
        db.flush()
        analysis = Analysis(document_id=document.id, title=title)
        db.add(analysis)
        db.flush()
        created.append(analysis.id)
        return analysis

    yield make

    for analysis_id in created:
        obj = db.get(Analysis, analysis_id)
        if obj:
            db.delete(obj)
    db.commit()


class TestLexicon:
    def test_finds_celestial_terms(self):
        matches = lexicon.find_entities(
            "The sun became black and the moon as blood, and Jupiter stood in Aries."
        )
        found = {m.entry.canonical for m in matches}
        assert {"Sun", "Moon", "Jupiter", "Aries"} <= found

    def test_detects_eclipse_idiom_not_just_the_word(self):
        matches = lexicon.find_entities("and the moon became as blood")
        assert any(m.entry.canonical == "Lunar eclipse" for m in matches)

    @pytest.mark.parametrize(
        ("text", "canonical"),
        [
            ("MUL.MUL", "Pleiades"),
            ("Kṛttikā", "Pleiades"),
            ("Krittika", "Pleiades"),
            ("Kimah", "Pleiades"),
            ("昴宿", "Pleiades"),
            ("the Mao lodge", "Pleiades"),
            ("Sopdet", "Sirius"),
            ("Sothis", "Sirius"),
            ("Seirios", "Sirius"),
            ("KAK.SI.SÁ", "Sirius"),
            ("Tianlang", "Sirius"),
            ("Meskhetyu", "Ursa Major"),
            ("Saptarishi", "Ursa Major"),
            ("the Seven Rishis", "Ursa Major"),
            ("Seven Macaw", "Ursa Major"),
            ("Wuqub Kaqix", "Ursa Major"),
            ("Beidou", "Ursa Major"),
            ("Rohini", "Aldebaran"),
            ("Dilbat", "Venus"),
            ("Taibai", "Venus"),
            ("Galaxias", "Milky Way"),
            ("Tianhe", "Milky Way"),
            ("the Sky River", "Milky Way"),
            ("參宿", "Orion"),
            ("畢宿", "Hyades"),
            ("心宿", "Antares"),
        ],
    )
    def test_native_star_names_are_aliases(self, text, canonical):
        found = {m.entry.canonical for m in lexicon.find_entities(text)}
        assert canonical in found

    @pytest.mark.parametrize(
        "text",
        # Short romanised lodge names are ordinary words and surnames; the bare
        # characters are common words. Neither may be read as a star.
        ["Mao Zedong", "Shen Kuo", "Bi Sheng", "Xin Zhui", "他參加了", "畢業", "心裡"],
    )
    def test_short_chinese_lodge_names_do_not_collide(self, text):
        assert lexicon.find_entities(text) == []

    def test_sacred_numbers_spelled_and_numeric(self):
        numbers = lexicon.find_sacred_numbers(
            "his number is Six hundred threescore and six, and 144000 were sealed"
        )
        values = {n["number"] for n in numbers}
        assert values == {"666", "144000"}

    def test_positional_digits_are_not_treated_as_numerology(self):
        """A Long Count or verse reference contains digits that mean position, not value."""
        numbers = lexicon.find_sacred_numbers("Long count 9.12.11.5.18 and Daniel 8:14")
        assert numbers == []

    def test_enclosed_phrases_do_not_double_count(self):
        numbers = lexicon.find_sacred_numbers("an hundred forty and four thousand")
        assert [n["number"] for n in numbers] == ["144000"]

    def test_prophecy_markers(self):
        markers = lexicon.find_prophecy_markers(
            "Thus saith the LORD: in the last days it shall come to pass"
        )
        labels = {m["marker"] for m in markers}
        assert "Prophetic messenger formula" in labels
        assert "Eschatological time marker" in labels

    def test_regnal_year_captures_a_bounded_ruler_name(self):
        dates = lexicon.find_date_expressions(
            "In the third year of the reign of Belshazzar king of Babylon a vision appeared."
        )
        regnal = next(d for d in dates if d["kind"] == "regnal_year_spelled")
        assert regnal["groups"] == ["third", "Belshazzar"]

    def test_date_expressions_do_not_overlap(self):
        dates = lexicon.find_date_expressions("In 587 BC and 9.12.11.5.18 and 40 days")
        spans = sorted((d["start"], d["end"]) for d in dates)
        for (_, end), (start, _) in zip(spans, spans[1:]):
            assert end <= start


class TestOfflineEngine:
    def test_detects_english(self):
        result = offline_engine.detect_language("The sun shall be turned into darkness")
        assert result["language_code"] == "en"
        assert result["script"] == "Latin"

    def test_detects_archaic_register(self):
        result = offline_engine.detect_language(
            "Thou shalt behold, and verily the LORD saith unto thee, hath spoken"
        )
        assert result["register"] and "Early Modern" in result["register"]

    @pytest.mark.parametrize(
        "text,code",
        [
            ("ἐν ἀρχῇ ἦν ὁ λόγος καὶ ὁ λόγος ἦν πρὸς τὸν θεόν", "el"),
            ("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם", "he"),
            ("天命之謂性率性之謂道修道之謂教", "zh"),
        ],
    )
    def test_detects_non_latin_scripts(self, text, code):
        result = offline_engine.detect_language(text)
        assert result["language_code"] == code
        assert result["needs_translation"] is True

    def test_resolvable_and_unresolvable_dates_are_distinguished(self):
        result = offline_engine.extract_dates(
            "In 587 BC, in the third year of the reign of Belshazzar, after 40 days."
        )
        by_kind = {d["kind"]: d for d in result["date_expressions"]}
        assert by_kind["bce_year"]["resolvable"] is True
        assert by_kind["bce_year"]["astronomical_year"] == -586
        assert by_kind["regnal_year_spelled"]["resolvable"] is False
        assert "accession" in by_kind["regnal_year_spelled"]["blocker"]
        assert by_kind["duration_days"]["resolvable"] is False

    def test_interpretive_tasks_are_refused_rather_than_faked(self):
        """A rule engine inventing 'traditional interpretations' is the exact failure the
        platform exists to prevent."""
        for task in (
            "traditional_interpretation",
            "scholarly_views",
            "alternative_interpretations",
            "historical_context",
            "symbolism",
            "translate",
        ):
            result = offline_engine.handle(task, "<text>anything</text>")
            assert result["offline_unavailable"] is True
            assert result["reason"]

    def test_mechanical_tasks_are_actually_performed(self):
        for task in ("detect_language", "extract_entities", "extract_dates", "detect_astronomical"):
            result = offline_engine.handle(task, "<text>the sun and the moon in 587 BC</text>")
            assert "offline_unavailable" not in result


class TestProvider:
    def test_offline_provider_is_selected_without_a_key(self):
        assert get_provider().name == "offline"

    def test_offline_provider_returns_parseable_json(self):
        provider = OfflineProvider()
        response = provider.complete("sys", "<task>detect_language</task><text>hello world</text>")
        assert response.json()["language_code"]

    @pytest.mark.parametrize(
        "raw",
        [
            '{"a": 1}',
            '```json\n{"a": 1}\n```',
            'Here is the result:\n{"a": 1}\nHope that helps.',
            '```\n{"a": 1}```',
        ],
    )
    def test_json_extraction_tolerates_model_formatting(self, raw):
        assert extract_json(raw) == {"a": 1}

    def test_json_extraction_handles_braces_inside_strings(self):
        assert extract_json('{"a": "a } brace"}') == {"a": "a } brace"}

    def test_json_extraction_reports_failure(self):
        with pytest.raises(ValueError, match="no parseable JSON"):
            extract_json("no json at all here")


class TestEmbeddings:
    def test_identical_text_is_maximally_similar(self):
        vector = embed("the sun turned to darkness")
        assert cosine_similarity(vector, vector) == pytest.approx(1.0, abs=1e-6)

    def test_related_text_beats_unrelated(self):
        query = embed("the moon turned to blood at the eclipse")
        related = embed("the moon became as blood, a lunar eclipse")
        unrelated = embed("quarterly revenue guidance for the semiconductor sector")
        assert cosine_similarity(query, related) > cosine_similarity(query, unrelated)

    def test_empty_text_yields_a_zero_vector(self):
        assert not any(embed(""))

    def test_deterministic_across_calls(self):
        assert embed("Nebuchadnezzar") == embed("Nebuchadnezzar")

    def test_lexical_overlap_cross_check(self):
        assert jaccard_overlap("the sun and moon", "the sun and moon") == 1.0
        assert jaccard_overlap("sun moon", "quarterly earnings") == 0.0


class TestRetrieval:
    def test_quoted_passage_finds_its_source(self, db):
        hits = retrieve(
            db,
            "The sun shall be turned into darkness, and the moon into blood, before the "
            "great and terrible day of the LORD come.",
            limit=3,
        )
        assert hits
        assert "Joel" in hits[0].title
        assert hits[0].match_strength == "strong"

    def test_conceptual_question_reaches_the_scholarly_note(self, db):
        hits = retrieve(db, "is the blood moon prophecy really about a lunar eclipse", limit=5)
        assert any(h.kind == "scholarly_note" for h in hits)

    def test_irrelevant_query_returns_nothing(self, db):
        assert retrieve(db, "kubernetes ingress controller latency", limit=5) == []

    def test_hits_report_their_strength(self, db):
        for hit in retrieve(db, "seventy weeks are determined upon thy people", limit=3):
            assert hit.match_strength in ("strong", "moderate", "weak")
            assert 0.0 <= hit.score <= 1.0


class TestOrchestrator:
    def test_pipeline_has_eight_agents_in_dependency_order(self):
        agents = pipeline_description()
        assert [a["name"] for a in agents] == [
            "language",
            "source_identification",
            "entities",
            "calendar",
            "astronomy",
            "historical_context",
            "interpretation",
            "evidence",
        ]
        assert [a["progress_after"] for a in agents] == sorted(a["progress_after"] for a in agents)

    def test_calendar_and_astronomy_are_deterministic(self):
        """These must not consult a model: their output is arithmetic."""
        deterministic = {a["name"] for a in pipeline_description() if a["deterministic"]}
        assert deterministic == {"calendar", "astronomy"}

    def test_full_run_offline(self, db, analysis_factory, sample_text):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)

        assert analysis.status in (AnalysisStatus.COMPLETED, AnalysisStatus.PARTIAL)
        assert analysis.progress == 1.0
        assert analysis.claims
        assert analysis.reports
        assert len(analysis.agent_runs) == 8

    def test_source_text_is_always_recorded_verbatim(self, db, analysis_factory, sample_text):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)
        quotes = [c for c in analysis.claims if c.claim_type == ClaimType.SOURCE_TEXT]
        assert quotes
        assert any(sample_text[:60] in (c.quoted_text or "") for c in quotes)

    def test_every_claim_survives_the_contract(self, db, analysis_factory, sample_text):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)

        cited = {c.claim_id for c in analysis.references if c.claim_id}
        for claim in analysis.claims:
            if claim.claim_type in (ClaimType.VERIFIED_HISTORY, ClaimType.SCHOLARLY_INTERPRETATION):
                assert claim.id in cited, f"uncited: {claim.statement[:60]}"
            if claim.claim_type == ClaimType.ASTRONOMICAL_CALCULATION:
                assert claim.engine
            if claim.claim_type == ClaimType.AI_HYPOTHESIS:
                assert claim.confidence <= 0.55

    def test_offline_run_marks_interpretive_sections_unavailable(
        self, db, analysis_factory, sample_text
    ):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)
        skipped = {r.agent_name for r in analysis.agent_runs if r.status == "skipped"}
        assert {"historical_context", "interpretation"} <= skipped

        report = analysis.reports[0]
        interpretive = next(s for s in report.sections if s["key"] == "traditional_interpretations")
        assert interpretive["is_empty"]
        assert "language model" in interpretive["empty_reason"]

    def test_report_covers_every_specified_section(self, db, analysis_factory, sample_text):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)
        keys = {s["key"] for s in analysis.reports[0].sections}
        assert {
            "executive_summary",
            "original_text",
            "detected_language",
            "translation",
            "source_identification",
            "historical_context",
            "astronomical_references",
            "calendar_conversion",
            "timeline",
            "key_entities",
            "symbolism",
            "traditional_interpretations",
            "scholarly_views",
            "alternative_interpretations",
            "evidence",
            "confidence_ratings",
            "references",
            "further_reading",
        } <= keys

    def test_astronomy_declines_to_correlate_without_a_date(self, db, analysis_factory):
        """Matching eclipse imagery to an arbitrary year manufactures a coincidence."""
        analysis = analysis_factory("And the sun became black as sackcloth and the moon as blood.")
        run_analysis(db, analysis)
        statements = " ".join(c.statement for c in analysis.claims)
        assert "supplies no date" in statements

    def test_calculations_appear_when_a_date_is_present(self, db, analysis_factory):
        analysis = analysis_factory("In 587 BC Jerusalem fell to Babylon.")
        run_analysis(db, analysis)
        calculations = [
            c for c in analysis.claims if c.claim_type == ClaimType.ASTRONOMICAL_CALCULATION
        ]
        assert calculations
        assert all(c.engine and c.algorithm_reference for c in calculations)

    def test_trace_is_complete(self, db, analysis_factory, sample_text):
        analysis = analysis_factory(sample_text)
        run_analysis(db, analysis)
        for run in analysis.agent_runs:
            assert run.reasoning_summary
            assert run.status in ("succeeded", "failed", "skipped")
            assert run.duration_ms is not None

    def test_empty_analysis_still_produces_a_report(self, db, analysis_factory):
        """A text with nothing recognisable must not fail — it must say so."""
        analysis = analysis_factory("aaa bbb ccc ddd")
        run_analysis(db, analysis)
        assert analysis.reports
        assert analysis.reports[0].executive_summary


JOB_9_9 = "Which maketh Arcturus, Orion, and Pleiades, and the chambers of the south."


class TestAstromythologyMode:
    """The "Find the sky myths" mode (Part 5 of the astromythology build plan)."""

    @staticmethod
    def _run(db, analysis_factory, text: str):
        analysis = analysis_factory(text)
        analysis.options = {"mode": "astromythology"}
        db.flush()
        run_analysis(db, analysis)
        report = analysis.reports[-1]
        section = next(s for s in report.sections if s["key"] == "sky_myths")
        return analysis, report, section

    def test_the_mode_selects_its_own_pipeline(self):
        from app.agents.orchestrator import ASTROMYTH_PIPELINE, pipeline_for

        assert pipeline_for({"mode": "astromythology"}) is ASTROMYTH_PIPELINE
        agents = pipeline_description(ASTROMYTH_PIPELINE)
        assert [a["name"] for a in agents] == [
            "language",
            "source_identification",
            "entities",
            "calendar",
            "astronomy",
            "astromythology",
            "astromyth_synthesis",
            "evidence",
        ]
        assert [a["progress_after"] for a in agents] == sorted(a["progress_after"] for a in agents)

    def test_five_model_calls_instead_of_six(self):
        """The cost claim in CLAUDE.md, checked rather than asserted in prose."""
        from app.agents.orchestrator import ASTROMYTH_PIPELINE

        model_calling = [
            a for a in pipeline_description(ASTROMYTH_PIPELINE) if not a["deterministic"]
        ]
        default_calling = [a for a in pipeline_description() if not a["deterministic"]]
        assert len(model_calling) == 5
        assert len(default_calling) == 6
        assert "astromythology" not in {a["name"] for a in model_calling}

    def test_it_is_not_a_dating_mode(self):
        from app.services import entitlements

        assert entitlements.is_dating_mode("astromythology") is False

    def test_job_finds_orion_and_the_pleiades(self, db, analysis_factory):
        _, _, section = self._run(db, analysis_factory, JOB_9_9)
        slugs = [o["slug"] for o in section["data"]["objects"]]
        assert slugs == ["pleiades", "orion"]
        for obj in section["data"]["objects"]:
            assert [c["tradition"] for c in obj["cells"]] == [
                "babylonian",
                "greco_roman",
                "egyptian",
                "vedic",
                "chinese",
                "maya",
            ]

    def test_an_empty_cell_stays_empty(self, db, analysis_factory):
        """The Pleiades have no Egyptian entry. No claim may appear for that cell."""
        _, _, section = self._run(db, analysis_factory, JOB_9_9)
        pleiades = section["data"]["objects"][0]
        egyptian = next(c for c in pleiades["cells"] if c["tradition"] == "egyptian")
        assert egyptian["status"] == "none_attested"
        assert egyptian["note"]
        assert "native_name" not in egyptian
        assert not [
            c for c in section["claims"] if c["payload"].get("entry_id") == "pleiades:egyptian"
        ]

    def test_grid_claims_are_typed_and_cited_as_the_grid_types_them(self, db, analysis_factory):
        _, _, section = self._run(db, analysis_factory, JOB_9_9)
        identifications = [
            c for c in section["claims"] if c["payload"].get("kind") == "identification"
        ]
        accounts = [c for c in section["claims"] if c["payload"].get("kind") == "account"]
        # Five attested Pleiades cells and six attested Orion cells.
        assert len(identifications) == 11
        assert accounts
        for claim in identifications:
            assert claim["claim_type"] == "scholarly_interpretation"
        for claim in accounts:
            assert claim["claim_type"] == "traditional_interpretation"
        for claim in identifications + accounts:
            assert claim["references"], claim["statement"]
            assert all(r["verified"] for r in claim["references"])
            assert claim["payload"]["reviewed"] is False
            assert claim["payload"]["confidence_label"] in ("secure", "probable", "disputed")
            assert "contract_adjustments" not in claim["payload"]

    def test_no_date_and_no_era_computes_nothing(self, db, analysis_factory):
        analysis, _, section = self._run(db, analysis_factory, JOB_9_9)
        assert not [c for c in section["claims"] if c["claim_type"] == "astronomical_calculation"]
        assert section["data"]["computed"] is False
        assert section["data"]["computation_note"].startswith("No sky positions computed.")
        run = next(r for r in analysis.agent_runs if r.agent_name == "astromythology")
        assert "no date" in run.reasoning_summary

    def test_a_date_in_the_text_computes_risings_at_the_home_places(self, db, analysis_factory):
        _, _, section = self._run(
            db, analysis_factory, "In the year 432 BC Sirius rose before the Sun."
        )
        calculations = [
            c for c in section["claims"] if c["claim_type"] == "astronomical_calculation"
        ]
        assert calculations
        assert section["data"]["computed"] is True
        for claim in calculations:
            assert claim["engine"]
            assert "Vondrák" in claim["algorithm_reference"]
            assert claim["payload"]["year"] == -431
        memphis = next(c for c in calculations if c["payload"]["tradition"] == "egyptian")
        # Sirius has a sourced arcus visionis, so its first visibility is dated, and the
        # claim names where the value comes from.
        assert "first became visible before dawn" in memphis["statement"]
        assert memphis["payload"]["arcus_visionis_source_keys"] == ["gautschy-2011", "dejong-2006"]

    def test_a_star_without_a_sourced_arcus_visionis_is_not_dated(self, db, analysis_factory):
        _, _, section = self._run(db, analysis_factory, "In the year 432 BC the Pleiades rose.")
        calculations = [
            c for c in section["claims"] if c["claim_type"] == "astronomical_calculation"
        ]
        assert calculations
        for claim in calculations:
            assert "first became visible" not in claim["statement"]
            assert "no sourced arcus visionis" in claim["reasoning"]

    def test_offline_the_synthesis_refuses_and_the_rest_renders(self, db, analysis_factory):
        analysis, report, section = self._run(db, analysis_factory, JOB_9_9)
        runs = {r.agent_name: r.status for r in analysis.agent_runs}
        assert runs["astromyth_synthesis"] == "skipped"
        assert runs["astromythology"] == "succeeded"
        assert analysis.status in (AnalysisStatus.COMPLETED, AnalysisStatus.PARTIAL)
        assert section["data"]["synthesis"]["status"] == "skipped"
        assert "language model" in section["data"]["synthesis"]["note"]
        # The grid claims are still there, and so is the rest of the report.
        assert section["claims"]
        astronomy = next(s for s in report.sections if s["key"] == "astronomical_references")
        assert astronomy["claims"]

    def test_mao_zedong_is_not_the_pleiades(self, db, analysis_factory):
        _, _, section = self._run(db, analysis_factory, "Mao Zedong spoke at the meeting.")
        assert section["data"]["objects"] == []

    def test_the_ordinary_report_has_no_sky_myths_section(self, db, analysis_factory):
        analysis = analysis_factory(JOB_9_9)
        run_analysis(db, analysis)
        keys = [s["key"] for s in analysis.reports[-1].sections]
        assert "sky_myths" not in keys


class _ScriptedProvider:
    """Stands in for a model that misbehaves in exactly the ways the contract expects."""

    name = "scripted"
    model = "scripted-1"

    def __init__(self, reply: dict) -> None:
        self.reply = reply

    def complete(self, system, prompt, **_kwargs):
        import json

        from app.agents.provider import LLMResponse

        return LLMResponse(text=json.dumps(self.reply), provider=self.name, model=self.model)


class TestAstromythSynthesisAgent:
    @staticmethod
    def _ctx(db):
        from app.agents.base import AnalysisContext

        ctx = AnalysisContext(
            analysis_id="x", text=JOB_9_9, normalized_text=JOB_9_9, db=db,
            options={"mode": "astromythology"},
        )  # fmt: skip
        ctx.astromyth = {"entry_ids": ["pleiades:babylonian", "orion:greco_roman"]}
        return ctx

    def _execute(self, db, reply):
        from app.agents.astromythology import AstromythSynthesisAgent

        return AstromythSynthesisAgent(provider=_ScriptedProvider(reply)).execute(self._ctx(db))

    def test_evidence_typed_output_is_downgraded(self, db):
        result = self._execute(
            db,
            {
                "text_notes": [
                    {
                        "sky_object": "orion",
                        "statement": "Orion rose heliacally in Job's time.",
                        "claim_type": "astronomical_calculation",
                    }
                ],
                "hypotheses": [],
            },
        )
        (claim,) = result.claims
        assert claim.claim_type is ClaimType.AI_HYPOTHESIS
        assert claim.payload["contract_adjustments"]

    def test_at_most_five_hypotheses_and_each_rests_on_a_listed_entry(self, db):
        hypotheses = [
            {"statement": f"Link {i}.", "entry_ids": ["orion:greco_roman"], "confidence": 0.9}
            for i in range(8)
        ] + [{"statement": "Rests on nothing listed.", "entry_ids": ["sirius:egyptian"]}]
        result = self._execute(db, {"text_notes": [], "hypotheses": hypotheses})
        assert len(result.claims) == 5
        for claim in result.claims:
            assert claim.claim_type is ClaimType.AI_HYPOTHESIS
            assert claim.confidence <= 0.55
            assert claim.payload["entry_ids"] == ["orion:greco_roman"]
        assert result.data["dropped_hypotheses"] == 4

    def test_nothing_to_read_against_means_no_model_call(self, db):
        from app.agents.astromythology import AstromythSynthesisAgent
        from app.agents.base import AnalysisContext

        class Exploding:
            name, model = "exploding", "x"

            def complete(self, *_a, **_k):
                raise AssertionError("the model must not be called")

        ctx = AnalysisContext(analysis_id="x", text="t", normalized_text="t", db=db)
        result = AstromythSynthesisAgent(provider=Exploding()).execute(ctx)
        assert result.status == "skipped"
        assert result.claims == []
