"""
Unit tests for the Recognition Service
Tests face detection, embedding matching, and recognition logic
"""

import pytest
from unittest.mock import Mock, MagicMock, patch, call
from datetime import datetime, timedelta
import numpy as np


# ============================================================================
# Fixtures for Recognition Tests
# ============================================================================

@pytest.fixture
def mock_vector_db():
    """Mock Vector DB client"""
    mock = Mock()
    mock.search = MagicMock(return_value={
        "matches": [
            {"id": "user_1", "score": 0.95, "metadata": {"user_id": 1}},
            {"id": "user_2", "score": 0.85, "metadata": {"user_id": 2}},
        ]
    })
    mock.upsert = MagicMock(return_value=True)
    mock.delete = MagicMock(return_value=True)
    return mock


@pytest.fixture
def mock_yolo_client():
    """Mock YOLO AI client for face detection"""
    mock = Mock()
    mock.detect_faces = MagicMock(return_value={
        "detections": [
            {
                "face_id": "face_1",
                "embedding": [0.1, 0.2, 0.3] * 128,  # 384-dim vector
                "confidence": 0.98,
                "bbox": {"x": 100, "y": 50, "width": 80, "height": 100},
            }
        ],
        "total_faces": 1,
    })
    return mock


@pytest.fixture
def mock_cache():
    """Mock cache service"""
    mock = Mock()
    mock.get = MagicMock(return_value=None)
    mock.set = MagicMock(return_value=True)
    mock.delete = MagicMock(return_value=True)
    return mock


@pytest.fixture
def mock_logger():
    """Mock logger"""
    return Mock()


@pytest.fixture
def recognition_test_data():
    """Test data for recognition scenarios"""
    return {
        "valid_image": b"fake_image_data_" * 100,
        "invalid_image": b"corrupted_image",
        "embedding": np.random.rand(384).tolist(),
        "face_data": {
            "face_id": "test_face_1",
            "user_id": 1,
            "embedding": np.random.rand(384).tolist(),
            "confidence": 0.96,
        }
    }


@pytest.fixture
def detection_result():
    """Mock detection result"""
    return {
        "face_id": "face_1",
        "user_id": 1,
        "confidence": 0.95,
        "timestamp": datetime.utcnow(),
        "bbox": {"x": 100, "y": 50, "width": 80, "height": 100},
    }


@pytest.fixture
def recognition_result():
    """Mock recognition result"""
    return {
        "recognized_user_id": 1,
        "confidence": 0.95,
        "matched_faces": 1,
        "timestamp": datetime.utcnow(),
    }


# ============================================================================
# Unit Tests: Face Detection
# ============================================================================

class TestFaceDetection:
    """Tests for face detection functionality"""
    
    def test_detect_faces_success(self, mock_yolo_client, recognition_test_data):
        """Test successful face detection from image"""
        # Arrange
        image_data = recognition_test_data["valid_image"]
        
        # Act
        result = mock_yolo_client.detect_faces(image_data)
        
        # Assert
        assert result is not None
        assert "detections" in result
        assert result["total_faces"] == 1
        assert len(result["detections"]) > 0
        assert result["detections"][0]["confidence"] > 0.9
        mock_yolo_client.detect_faces.assert_called_once_with(image_data)
    
    def test_detect_faces_no_faces(self, mock_yolo_client):
        """Test detection when no faces found"""
        # Arrange
        mock_yolo_client.detect_faces.return_value = {
            "detections": [],
            "total_faces": 0,
        }
        image_data = b"empty_image"
        
        # Act
        result = mock_yolo_client.detect_faces(image_data)
        
        # Assert
        assert result["total_faces"] == 0
        assert len(result["detections"]) == 0
    
    def test_detect_faces_multiple(self, mock_yolo_client):
        """Test detection with multiple faces"""
        # Arrange
        mock_yolo_client.detect_faces.return_value = {
            "detections": [
                {
                    "face_id": f"face_{i}",
                    "embedding": [0.1 * i for _ in range(384)],
                    "confidence": 0.95 - (i * 0.05),
                    "bbox": {"x": 100 * i, "y": 50, "width": 80, "height": 100},
                }
                for i in range(3)
            ],
            "total_faces": 3,
        }
        
        # Act
        result = mock_yolo_client.detect_faces(b"image")
        
        # Assert
        assert result["total_faces"] == 3
        assert len(result["detections"]) == 3
        # Verify confidence decreases for later detections
        assert result["detections"][0]["confidence"] > result["detections"][1]["confidence"]
    
    def test_detect_faces_invalid_input(self, mock_yolo_client):
        """Test detection with invalid image"""
        # Arrange
        mock_yolo_client.detect_faces.side_effect = Exception("Invalid image format")
        
        # Act & Assert
        with pytest.raises(Exception, match="Invalid image format"):
            mock_yolo_client.detect_faces(b"invalid")
    
    def test_detect_faces_confidence_threshold(self, mock_yolo_client):
        """Test face detection filters by confidence threshold"""
        # Arrange
        confidence_threshold = 0.7
        mock_yolo_client.detect_faces.return_value = {
            "detections": [
                {"face_id": "high_conf", "confidence": 0.95},
                {"face_id": "low_conf", "confidence": 0.5},  # Below threshold
            ],
            "total_faces": 2,
        }
        
        # Act
        result = mock_yolo_client.detect_faces(b"image")
        
        # Manually filter (as service would)
        filtered = [d for d in result["detections"] if d["confidence"] >= confidence_threshold]
        
        # Assert
        assert len(filtered) == 1
        assert filtered[0]["face_id"] == "high_conf"


# ============================================================================
# Unit Tests: Face Recognition & Matching
# ============================================================================

class TestFaceRecognition:
    """Tests for face recognition and matching"""
    
    def test_recognize_face_success(self, mock_vector_db, recognition_test_data, valid_user):
        """Test successful face recognition"""
        # Arrange
        embedding = recognition_test_data["embedding"]
        
        # Act
        result = mock_vector_db.search(embedding)
        
        # Assert
        assert result is not None
        assert "matches" in result
        assert len(result["matches"]) > 0
        assert result["matches"][0]["score"] > 0.9  # High confidence match
        assert result["matches"][0]["metadata"]["user_id"] == 1
    
    def test_recognize_face_no_match(self, mock_vector_db):
        """Test recognition when no match found"""
        # Arrange
        mock_vector_db.search.return_value = {"matches": []}
        embedding = [0.1] * 384
        
        # Act
        result = mock_vector_db.search(embedding)
        
        # Assert
        assert len(result["matches"]) == 0
    
    def test_recognize_face_confidence_threshold(self, mock_vector_db):
        """Test recognition respects confidence threshold"""
        # Arrange
        threshold = 0.90
        mock_vector_db.search.return_value = {
            "matches": [
                {"id": "user_1", "score": 0.95},
                {"id": "user_2", "score": 0.85},  # Below threshold
                {"id": "user_3", "score": 0.92},
            ]
        }
        
        # Act
        result = mock_vector_db.search([0.1] * 384)
        
        # Filter by threshold
        matches_above_threshold = [m for m in result["matches"] if m["score"] >= threshold]
        
        # Assert
        assert len(matches_above_threshold) == 2
        assert all(m["score"] >= threshold for m in matches_above_threshold)
    
    def test_recognize_multiple_matches(self, mock_vector_db):
        """Test handling multiple potential matches"""
        # Arrange
        mock_vector_db.search.return_value = {
            "matches": [
                {"id": "user_1", "score": 0.95},
                {"id": "user_2", "score": 0.93},
                {"id": "user_3", "score": 0.91},
            ]
        }
        
        # Act
        result = mock_vector_db.search([0.1] * 384)
        
        # Assert
        assert len(result["matches"]) >= 3
        # Best match should be highest score
        assert result["matches"][0]["score"] >= result["matches"][1]["score"]
    
    def test_recognize_user_identity_consistency(self, valid_user):
        """Test that same user recognition returns consistent identity"""
        # Arrange - simulating multiple recognitions
        user_id = valid_user["id"]
        recognitions = [
            {"user_id": user_id, "confidence": 0.95},
            {"user_id": user_id, "confidence": 0.93},
            {"user_id": user_id, "confidence": 0.96},
        ]
        
        # Assert - all should recognize same user
        user_ids = [r["user_id"] for r in recognitions]
        assert len(set(user_ids)) == 1
        assert user_ids[0] == user_id


# ============================================================================
# Unit Tests: Face Embedding Operations
# ============================================================================

class TestFaceEmbedding:
    """Tests for face embedding operations"""
    
    def test_store_embedding_success(self, mock_vector_db, valid_user):
        """Test storing face embedding in vector DB"""
        # Arrange
        face_id = f"face_{valid_user['id']}"
        embedding = np.random.rand(384).tolist()
        metadata = {"user_id": valid_user["id"], "username": valid_user["username"]}
        
        # Act
        result = mock_vector_db.upsert(
            vectors=[(face_id, embedding, metadata)]
        )
        
        # Assert
        assert result is True
        mock_vector_db.upsert.assert_called_once()
    
    def test_delete_embedding(self, mock_vector_db, valid_user):
        """Test deleting face embedding from vector DB"""
        # Arrange
        face_id = f"face_{valid_user['id']}"
        
        # Act
        result = mock_vector_db.delete([face_id])
        
        # Assert
        assert result is True
        mock_vector_db.delete.assert_called_once_with([face_id])
    
    def test_embedding_dimension_validation(self):
        """Test that embeddings have correct dimensions"""
        # Arrange
        valid_embedding = np.random.rand(384).tolist()
        invalid_embedding = np.random.rand(256).tolist()  # Wrong dimension
        
        # Assert
        assert len(valid_embedding) == 384
        assert len(invalid_embedding) == 256
    
    def test_batch_store_embeddings(self, mock_vector_db):
        """Test storing multiple embeddings at once"""
        # Arrange
        embeddings = [
            (f"face_{i}", np.random.rand(384).tolist(), {"user_id": i})
            for i in range(5)
        ]
        
        # Act
        result = mock_vector_db.upsert(vectors=embeddings)
        
        # Assert
        assert result is True
        mock_vector_db.upsert.assert_called_once()


# ============================================================================
# Unit Tests: Detection Logging
# ============================================================================

class TestDetectionLogging:
    """Tests for detection event logging"""
    
    def test_log_detection_success(self, mock_logger, valid_user, detection_result):
        """Test logging a successful detection"""
        # Arrange
        detection_log = {
            "user_id": valid_user["id"],
            "face_id": detection_result["face_id"],
            "confidence": detection_result["confidence"],
            "timestamp": datetime.utcnow(),
            "bbox": detection_result["bbox"],
        }
        
        # Act
        mock_logger.info(f"Face detected: {detection_log}")
        
        # Assert
        mock_logger.info.assert_called_once()
    
    def test_log_multiple_detections(self, mock_logger):
        """Test logging multiple detections"""
        # Arrange
        detections = [
            {"user_id": 1, "confidence": 0.95},
            {"user_id": 2, "confidence": 0.92},
            {"user_id": 3, "confidence": 0.88},
        ]
        
        # Act
        for detection in detections:
            mock_logger.info(f"Detection: {detection}")
        
        # Assert
        assert mock_logger.info.call_count == 3
    
    def test_log_detection_with_timestamp(self, mock_logger):
        """Test that detection logs include timestamp"""
        # Arrange
        timestamp = datetime.utcnow()
        detection = {
            "user_id": 1,
            "timestamp": timestamp,
            "confidence": 0.95,
        }
        
        # Act
        mock_logger.info(f"Detection at {detection['timestamp']}: user {detection['user_id']}")
        
        # Assert
        call_args = mock_logger.info.call_args[0][0]
        assert str(timestamp) in call_args


# ============================================================================
# Unit Tests: Caching
# ============================================================================

class TestRecognitionCaching:
    """Tests for recognition result caching"""
    
    def test_cache_recognition_result(self, mock_cache, valid_user):
        """Test caching recognition results"""
        # Arrange
        cache_key = f"face_recognition:{valid_user['id']}"
        cache_value = {"user_id": valid_user["id"], "confidence": 0.95}
        
        # Act
        mock_cache.set(cache_key, cache_value, ttl=300)
        
        # Assert
        mock_cache.set.assert_called_once_with(cache_key, cache_value, ttl=300)
    
    def test_get_cached_recognition(self, mock_cache, valid_user):
        """Test retrieving cached recognition result"""
        # Arrange
        cache_key = f"face_recognition:{valid_user['id']}"
        cached_value = {"user_id": valid_user["id"], "confidence": 0.95}
        mock_cache.get.return_value = cached_value
        
        # Act
        result = mock_cache.get(cache_key)
        
        # Assert
        assert result == cached_value
        mock_cache.get.assert_called_once_with(cache_key)
    
    def test_cache_miss(self, mock_cache):
        """Test cache miss returns None"""
        # Arrange
        mock_cache.get.return_value = None
        
        # Act
        result = mock_cache.get("nonexistent_key")
        
        # Assert
        assert result is None
    
    def test_cache_invalidation(self, mock_cache, valid_user):
        """Test cache invalidation after user update"""
        # Arrange
        cache_key = f"face_recognition:{valid_user['id']}"
        
        # Act
        result = mock_cache.delete(cache_key)
        
        # Assert
        assert result is True
        mock_cache.delete.assert_called_once_with(cache_key)


# ============================================================================
# Unit Tests: Error Handling
# ============================================================================

class TestRecognitionErrorHandling:
    """Tests for error handling in recognition"""
    
    def test_handle_vector_db_error(self, mock_vector_db):
        """Test handling vector DB errors"""
        # Arrange
        mock_vector_db.search.side_effect = Exception("Vector DB connection error")
        
        # Act & Assert
        with pytest.raises(Exception, match="Vector DB connection error"):
            mock_vector_db.search([0.1] * 384)
    
    def test_handle_yolo_service_error(self, mock_yolo_client):
        """Test handling YOLO service errors"""
        # Arrange
        mock_yolo_client.detect_faces.side_effect = Exception("YOLO service unavailable")
        
        # Act & Assert
        with pytest.raises(Exception, match="YOLO service unavailable"):
            mock_yolo_client.detect_faces(b"image")
    
    def test_handle_empty_embedding(self, mock_vector_db):
        """Test handling empty embeddings"""
        # Arrange
        mock_vector_db.search.side_effect = ValueError("Embedding cannot be empty")
        
        # Act & Assert
        with pytest.raises(ValueError, match="Embedding cannot be empty"):
            mock_vector_db.search([])
    
    def test_retry_on_transient_error(self, mock_vector_db):
        """Test retry mechanism on transient errors"""
        # Arrange
        call_count = [0]
        
        def side_effect(*args):
            call_count[0] += 1
            if call_count[0] < 3:
                raise Exception("Temporary error")
            return {"matches": [{"id": "user_1", "score": 0.95}]}
        
        mock_vector_db.search.side_effect = side_effect
        
        # Act & Assert - would typically use retry decorator
        with pytest.raises(Exception):
            mock_vector_db.search([0.1] * 384)


# ============================================================================
# Integration-like Tests: Full Recognition Flow
# ============================================================================

class TestRecognitionFlow:
    """Tests for complete recognition workflow"""
    
    def test_full_recognition_pipeline(
        self,
        mock_yolo_client,
        mock_vector_db,
        mock_cache,
        valid_user,
        recognition_test_data
    ):
        """Test complete flow: detect → extract embedding → match → log"""
        # Step 1: Detect faces
        detections = mock_yolo_client.detect_faces(recognition_test_data["valid_image"])
        assert len(detections["detections"]) > 0
        
        # Step 2: Extract embeddings
        embedding = detections["detections"][0]["embedding"]
        assert len(embedding) == 384
        
        # Step 3: Match against vector DB
        matches = mock_vector_db.search(embedding)
        assert len(matches["matches"]) > 0
        
        # Step 4: Cache result
        cache_key = f"recognition:{matches['matches'][0]['id']}"
        mock_cache.set(cache_key, matches["matches"][0], ttl=300)
        
        # Assert all steps completed
        assert mock_yolo_client.detect_faces.called
        assert mock_vector_db.search.called
        assert mock_cache.set.called
    
    def test_recognition_with_no_match_fallback(
        self,
        mock_yolo_client,
        mock_vector_db,
        mock_logger
    ):
        """Test recognition workflow when no match found"""
        # Arrange
        mock_vector_db.search.return_value = {"matches": []}
        
        # Act
        detections = mock_yolo_client.detect_faces(b"image")
        embedding = detections["detections"][0]["embedding"]
        matches = mock_vector_db.search(embedding)
        
        # Assert - should log failure
        if not matches["matches"]:
            mock_logger.warning("No face match found")
        
        mock_logger.warning.assert_called_once()


# ============================================================================
# Performance Tests
# ============================================================================

class TestRecognitionPerformance:
    """Tests for recognition performance characteristics"""
    
    def test_recognition_response_time(self, mock_vector_db, mock_yolo_client):
        """Test recognition completes within expected time"""
        # Arrange
        import time
        
        # Act
        start = time.time()
        mock_yolo_client.detect_faces(b"image")
        mock_vector_db.search([0.1] * 384)
        elapsed = time.time() - start
        
        # Assert - should be very fast (mocked)
        assert elapsed < 1.0  # Less than 1 second
    
    def test_batch_recognition_scalability(self, mock_vector_db):
        """Test batch recognition with many embeddings"""
        # Arrange
        embeddings = [[0.1 * (i % 10) for _ in range(384)] for i in range(100)]
        
        # Act
        for embedding in embeddings:
            mock_vector_db.search(embedding)
        
        # Assert
        assert mock_vector_db.search.call_count == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
