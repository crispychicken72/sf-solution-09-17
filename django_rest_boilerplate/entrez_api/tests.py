from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from .models import Note


## TODO: redo this
####################
#
# TODO:
class NoteAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        # Create some test notes
        self.note1 = Note.objects.create(
            session_id="session1",
            therapist_id="therapist1",
            patient_id="patient1",
            content="First note"
        )
        self.note2 = Note.objects.create(
            session_id="session2",
            therapist_id="therapist2",
            patient_id="patient2",
            content="Second note"
        )

    def test_get_all_notes(self):
        """Test retrieving all notes"""
        response = self.client.get("/api/v1/notes/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_filter_by_therapist(self):
        """Test filtering notes by therapist_id"""
        # remember that the below mimics a query parameter like the following: GET /api/v1/notes/?therapist_id=therapist1
        response = self.client.get("/api/v1/notes/", {"therapist_id": "therapist1"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        # remember the response has multiple fields so we grab the therapist id to confirm
        self.assertEqual(response.data[0]["therapist_id"], "therapist1")

    def test_create_note(self):
        prevCount = Note.objects.count()
        """Test creating a new note via POST"""
        data = {
            "session_id": "session3",
            "therapist_id": "therapist3",
            "patient_id": "patient3",
            "content": "Third note"
        }
        response = self.client.post("/api/v1/notes/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_202_CREATED)
        self.assertEqual(Note.objects.count(), prevCount + 1)
        self.assertEqual(Note.objects.last().session_id, "session3")

    def test_custom_notes_view(self):
        url = reverse("custom-notes")  # resolves to /api/v1/entrez_api/custom/
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("message", response.data)
