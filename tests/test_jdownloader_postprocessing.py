"""Test JDownloader2 post-processing features."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.services.jdownloader_client import JDownloaderClient


class TestJDownloaderPostProcessing:
    """Test post-processing features for JDownloader2."""
    
    @pytest.fixture
    def mock_client(self):
        """Create a mock JDownloader client."""
        with patch('app.services.jdownloader_client.requests'):
            client = JDownloaderClient(
                email="test@example.com",
                password="test_password",
                local_url="http://localhost:3128"
            )
            client.use_local_api = True
            client.enable_local_api_attempts = True
            yield client
    
    def test_query_linkgrabber(self, mock_client):
        """Test querying LinkGrabber."""
        with patch('app.services.jdownloader_client.requests.post') as mock_post:
            # Mock packages response
            mock_packages_response = Mock()
            mock_packages_response.json.return_value = [
                {
                    'uuid': 'pkg-123',
                    'name': 'Test Game',
                    'bytesTotal': 10000000000
                }
            ]
            mock_packages_response.raise_for_status = Mock()
            
            # Mock links response
            mock_links_response = Mock()
            mock_links_response.json.return_value = [
                {
                    'uuid': 'link-1',
                    'name': 'game.nsp',
                    'bytesTotal': 5000000000,
                    'availability': 'ONLINE'
                },
                {
                    'uuid': 'link-2',
                    'name': 'game_mirror.nsp',
                    'bytesTotal': 5000000000,
                    'availability': 'ONLINE'
                }
            ]
            mock_links_response.raise_for_status = Mock()
            
            mock_post.side_effect = [mock_packages_response, mock_links_response]
            
            result = mock_client.query_linkgrabber()
            
            assert len(result) == 1
            assert result[0]['package']['name'] == 'Test Game'
            assert len(result[0]['links']) == 2
            assert mock_post.call_count == 2
    
    def test_remove_offline_links(self, mock_client):
        """Test removing offline links."""
        with patch.object(mock_client, 'query_linkgrabber') as mock_query:
            with patch.object(mock_client, '_remove_links') as mock_remove:
                # Mock response with offline links
                mock_query.return_value = [
                    {
                        'package': {'uuid': 'pkg-1', 'name': 'Test Package'},
                        'links': [
                            {
                                'uuid': 'link-1',
                                'name': 'online_file.nsp',
                                'availability': 'ONLINE'
                            },
                            {
                                'uuid': 'link-2',
                                'name': 'offline_file.nsp',
                                'availability': 'OFFLINE'
                            },
                            {
                                'uuid': 'link-3',
                                'name': 'temp_offline_file.nsp',
                                'availability': 'TEMP_OFFLINE'
                            }
                        ]
                    }
                ]
                
                removed_count = mock_client.remove_offline_links()
                
                assert removed_count == 2
                mock_remove.assert_called_once()
                # Check that correct UUIDs were passed
                call_args = mock_remove.call_args[0][0]
                assert 'link-2' in call_args
                assert 'link-3' in call_args
                assert 'link-1' not in call_args
    
    def test_normalize_duplicate_files_by_size(self, mock_client):
        """Test normalizing duplicate files by size."""
        with patch.object(mock_client, 'query_linkgrabber') as mock_query:
            with patch.object(mock_client, '_rename_links') as mock_rename:
                # Mock response with duplicate files
                mock_query.return_value = [
                    {
                        'package': {'uuid': 'pkg-1', 'name': 'Test Game'},
                        'links': [
                            {
                                'uuid': 'link-1',
                                'name': 'game.nsp',
                                'bytesTotal': 5000000000,
                                'availability': 'ONLINE'
                            },
                            {
                                'uuid': 'link-2',
                                'name': 'game_mirror1.nsp',
                                'bytesTotal': 5000000000,
                                'availability': 'ONLINE'
                            },
                            {
                                'uuid': 'link-3',
                                'name': 'game_mirror2.nsp',
                                'bytesTotal': 5000000000,
                                'availability': 'ONLINE'
                            },
                            {
                                'uuid': 'link-4',
                                'name': 'update.nsp',
                                'bytesTotal': 1000000000,
                                'availability': 'ONLINE'
                            }
                        ]
                    }
                ]
                
                stats = mock_client.normalize_duplicate_files_by_size()
                
                assert stats['packages_processed'] == 1
                assert stats['files_renamed'] == 2  # Two duplicates renamed to match first
                mock_rename.assert_called_once()
                
                # Check rename operations
                rename_ops = mock_rename.call_args[0][0]
                assert len(rename_ops) == 2
                assert all(op['new_name'] == 'game.nsp' for op in rename_ops)
    
    def test_normalize_no_duplicates(self, mock_client):
        """Test normalization with no duplicates."""
        with patch.object(mock_client, 'query_linkgrabber') as mock_query:
            with patch.object(mock_client, '_rename_links') as mock_rename:
                # Mock response with no duplicate files
                mock_query.return_value = [
                    {
                        'package': {'uuid': 'pkg-1', 'name': 'Test Game'},
                        'links': [
                            {
                                'uuid': 'link-1',
                                'name': 'game.nsp',
                                'bytesTotal': 5000000000,
                                'availability': 'ONLINE'
                            },
                            {
                                'uuid': 'link-2',
                                'name': 'update.nsp',
                                'bytesTotal': 1000000000,
                                'availability': 'ONLINE'
                            }
                        ]
                    }
                ]
                
                stats = mock_client.normalize_duplicate_files_by_size()
                
                assert stats['packages_processed'] == 1
                assert stats['files_renamed'] == 0
                mock_rename.assert_not_called()
    
    def test_remove_offline_links_none_found(self, mock_client):
        """Test removing offline links when none exist."""
        with patch.object(mock_client, 'query_linkgrabber') as mock_query:
            with patch.object(mock_client, '_remove_links') as mock_remove:
                # Mock response with only online links
                mock_query.return_value = [
                    {
                        'package': {'uuid': 'pkg-1', 'name': 'Test Package'},
                        'links': [
                            {
                                'uuid': 'link-1',
                                'name': 'online_file.nsp',
                                'availability': 'ONLINE'
                            }
                        ]
                    }
                ]
                
                removed_count = mock_client.remove_offline_links()
                
                assert removed_count == 0
                mock_remove.assert_not_called()
