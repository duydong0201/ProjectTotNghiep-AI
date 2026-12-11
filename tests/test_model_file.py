import struct

import numpy as np

from spike_ai.export_cpp import MODEL_FILE_MAGIC, render_model_file


def test_model_file_layout_is_read_back_exactly():
    bundle = {
        "schema": "v1",
        "features": ["a", "b"],
        "classes": ["None", "Set"],
        "golden_X": [[1.0, 2.0]],
        "golden_proba": [[0.25, 0.75]],
    }
    tables = [
        {
            "left": [1, -1, -1],
            "right": [2, -1, -1],
            "feature": [1, -2, -2],
            "threshold": [0.1, -2.0, -2.0],
            "proba": [[0.5, 0.5], [1.0, 0.0], [0.25, 0.75]],
        }
    ]
    data = render_model_file(bundle, tables)

    assert data[:4] == MODEL_FILE_MAGIC
    assert struct.unpack_from("<5I", data, 4) == (1, 2, 2, 1, 1)
    pos = 24
    texts = []
    for _ in range(5):
        (n,) = struct.unpack_from("<H", data, pos)
        texts.append(data[pos + 2 : pos + 2 + n].decode())
        pos += 2 + n
    assert texts == ["v1", "a", "b", "None", "Set"]
    assert struct.unpack_from("<I", data, pos) == (3,)
    pos += 4
    assert struct.unpack_from("<3id", data, pos) == (1, 2, 1, 0.1)
    assert struct.unpack_from("<3id", data, pos + 20) == (-1, -1, 0, 0.0)
    pos += 60
    np.testing.assert_array_equal(np.frombuffer(data, "<f4", 6, pos), [0.5, 0.5, 1.0, 0.0, 0.25, 0.75])
    pos += 24
    np.testing.assert_array_equal(np.frombuffer(data, "<f4", 4, pos), [1.0, 2.0, 0.25, 0.75])
    assert pos + 16 == len(data)
