import pandas as pd
import pytest


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "name": ["alice", "bob", "carol", "dave", None],
        "score": [10.0, 20.0, 30.0, 40.0, 50.0],
    })
