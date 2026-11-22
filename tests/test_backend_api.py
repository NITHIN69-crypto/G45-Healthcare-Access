"""FastAPI integration checks using a temporary, isolated SQLite database."""
from __future__ import annotations

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app.core.config import PROJECT_ROOT, settings
from backend.app.database.connection import connect, database_connection, get_db, initialize_database
from backend.app.main import create_app
from backend.app.services.ml_service import ModelArtifactError, ReferenceLCA
from backend.app.services.research_data import seed_aggregate_research


class BackendIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix="g45-backend-test-")
        cls.db_path=Path(cls.temp.name)/"test.db"
        initialize_database(cls.db_path)
        with database_connection(cls.db_path) as connection:
            cls.seed_counts=seed_aggregate_research(connection,PROJECT_ROOT)
        cls.app=create_app()
        def override_db():
            with database_connection(cls.db_path) as connection: yield connection
        cls.app.dependency_overrides[get_db]=override_db
        cls.client=TestClient(cls.app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close(); cls.temp.cleanup()

    def test_health_endpoint_reports_database_connectivity(self):
        with patch("backend.app.api.routes.health.connect",side_effect=lambda: connect(self.db_path)):
            response=self.client.get("/api/health")
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()["database_connected"])
        self.assertEqual(response.json()["status"],"ok")

    def test_dashboard_and_datasets_use_real_aggregate_results(self):
        response=self.client.get("/api/dashboard/summary")
        self.assertEqual(response.status_code,200)
        data=response.json()
        self.assertEqual(data["analytical_cohort_size"],5842)
        self.assertEqual(data["eligible_clustering_population"],3724)
        self.assertEqual(data["provisional_class_count"],3)
        self.assertEqual(data["unweighted_cluster_counts"],{"1":427,"2":2105,"3":1192})
        quality=self.client.get("/api/datasets/1/quality")
        self.assertEqual(quality.status_code,200)
        self.assertEqual(quality.json()["summary"]["incomplete_keys"],8)

    def test_pipeline_and_experiment_retrieval(self):
        self.assertEqual(self.client.get("/api/pipeline/runs").json()[0]["status"],"completed")
        experiment=self.client.get("/api/experiments/1")
        self.assertEqual(experiment.status_code,200)
        self.assertEqual(experiment.json()["algorithm"],"StepMix binary latent class analysis")
        self.assertEqual(experiment.json()["dataset_version"],"2025.1")
        self.assertEqual(experiment.json()["evaluation_information"]["external_validation_status"],"outstanding_not_performed")

    def test_clusters_evaluation_and_district_aggregates(self):
        clusters=self.client.get("/api/clusters").json()
        self.assertEqual(len(clusters),3)
        self.assertIn("long_wait",clusters[0]["barrier_response_probabilities"])
        profile=self.client.get(f"/api/clusters/{clusters[0]['id']}/profile")
        self.assertEqual(profile.status_code,200)
        validation=self.client.get("/api/evaluation/validation").json()
        self.assertAlmostEqual(validation["ari_mean"],0.9655663108458505,places=5)
        self.assertEqual(validation["external_validation_status"],"outstanding_not_performed")
        self.assertEqual(len(self.client.get("/api/evaluation/model-selection").json()["candidates"]),5)
        districts=self.client.get("/api/districts").json()
        self.assertGreater(len(districts),0)
        self.assertIn("household_to_facility_distance",districts[0]["unavailable_metrics"])

    def test_interventions_are_labeled_planning_considerations(self):
        response=self.client.get("/api/interventions")
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()),3)
        self.assertTrue(all(x["evidence_type"]=="descriptive_planning_consideration" for x in response.json()))

    def test_documented_route_groups_and_not_found_handling(self):
        for path in [
            "/api/datasets", "/api/datasets/1", "/api/pipeline/runs", "/api/pipeline/runs/1",
            "/api/experiments", "/api/clusters", "/api/evaluation", "/api/evaluation/stability",
            "/api/evaluation/model-selection", "/api/evaluation/validation", "/api/districts",
            "/api/districts/27/summary", "/api/interventions",
        ]:
            with self.subTest(path=path): self.assertEqual(self.client.get(path).status_code,200)
        for path in ["/api/datasets/999", "/api/pipeline/runs/999", "/api/experiments/999", "/api/clusters/999", "/api/districts/999", "/api/interventions/999"]:
            with self.subTest(path=path): self.assertEqual(self.client.get(path).status_code,404)
        with patch("backend.app.core.security.settings",replace(settings,api_key="integration-test-key")):
            headers={"X-API-Key":"integration-test-key"}
            self.assertEqual(self.client.get("/api/reports/999",headers=headers).status_code,404)
            self.assertEqual(self.client.get("/api/reports",headers={"X-API-Key":"wrong"}).status_code,401)

    def test_reports_require_api_key_and_use_allowlisted_artifacts(self):
        with patch("backend.app.core.security.settings",replace(settings,api_key="integration-test-key")):
            self.assertEqual(self.client.get("/api/reports").status_code,401)
            headers={"X-API-Key":"integration-test-key"}
            response=self.client.get("/api/reports",headers=headers)
            self.assertEqual(response.status_code,200)
            detail=self.client.get(f"/api/reports/{response.json()[0]['id']}",headers=headers)
            self.assertEqual(detail.status_code,200)
            self.assertTrue(detail.json()["content"].startswith("# "))

    def test_reference_model_reproduces_and_rejects_incompatible_input(self):
        artifact=PROJECT_ROOT/"artifacts/phase4/reference_lca_k3.json"
        model=ReferenceLCA.load(artifact)
        example={key:0 for key in model.features}
        result=model.classify(example)
        self.assertEqual(result["model_version"],"g45-phase2b-lca-k3-reference-v1")
        with self.assertRaises(ValueError): model.predict_proba({"barrier_reported_long_wait":1})
        with tempfile.TemporaryDirectory() as tmp:
            broken=Path(tmp)/"bad.json"; broken.write_text("{}",encoding="utf-8")
            with self.assertRaises(ModelArtifactError): ReferenceLCA.load(broken)

    def test_aggregate_seed_upserts_without_duplicate_research_records(self):
        with database_connection(self.db_path) as connection:
            seed_aggregate_research(connection,PROJECT_ROOT)
            for table, expected in [("datasets",1),("dataset_sources",1),("experiments",1),("preprocessing_runs",1),("model_versions",1),("cluster_profiles",3),("cluster_prevalence",3),("evaluation_metrics",8),("validation_runs",1),("district_statistics",34),("intervention_profiles",3),("reports",8),("processing_jobs",1)]:
                with self.subTest(table=table):
                    self.assertEqual(connection.execute("SELECT count(*) FROM " + table).fetchone()[0],expected)


if __name__=="__main__": unittest.main()
