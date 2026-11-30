import struct
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Endian Byte Viewer", layout="wide")
st.title("🔢 Endian Byte Viewer")

TYPES = {
    "int8":    ("b", 1), "uint8":  ("B", 1),
    "int16":   ("h", 2), "uint16": ("H", 2),
    "int32":   ("i", 4), "uint32": ("I", 4),
    "int64":   ("q", 8), "uint64": ("Q", 8),
    "float32": ("f", 4), "float64": ("d", 8),
}
ORDER = {"Little-endian": "<", "Big-endian": ">"}


def byte_table(data: bytes) -> pd.DataFrame:
    return pd.DataFrame({
        "Offset": [f"+{i}" for i in range(len(data))],
        "Hex": [f"{b:02X}" for b in data],
        "Decimal": list(data),
        "Binary": [f"{b:08b}" for b in data],
        "ASCII": [chr(b) if 32 <= b < 127 else "." for b in data],
    })


def hex_line(data: bytes) -> str:
    return " ".join(f"{b:02X}" for b in data)


def parse_value(text: str, tname: str):
    if tname.startswith("float"):
        return float(text)
    return int(text, 0)  # supports 123, 0xFF, 0b101


mode = st.radio("Mode", ["Value → Bytes", "Bytes → Value"], horizontal=True)

if mode == "Value → Bytes":
    c1, c2 = st.columns([2, 1])
    tname = c2.selectbox("Data type", list(TYPES), index=5)
    default = "3.14159" if tname.startswith("float") else "305419896"
    text = c1.text_input("Value (decimal, 0x hex, or 0b binary for ints)", default)

    fmt, size = TYPES[tname]
    try:
        val = parse_value(text.strip(), tname)
        packed = {n: struct.pack(p + fmt, val) for n, p in ORDER.items()}
    except (ValueError, struct.error, OverflowError) as e:
        st.error(f"Cannot encode value as {tname}: {e}")
        st.stop()

    st.caption(f"{tname} · {size} byte(s)")
    cols = st.columns(2)
    for col, (name, data) in zip(cols, packed.items()):
        with col:
            st.subheader(name)
            st.code(hex_line(data), language=None)
            st.dataframe(byte_table(data), hide_index=True, use_container_width=True)

    if packed["Little-endian"] == packed["Big-endian"]:
        st.info("Both byte orders give identical bytes (palindromic or single-byte).")
    st.markdown("**Memory view (address increases →)**")
    st.code(
        "LE: " + hex_line(packed["Little-endian"]) + "\n"
        "BE: " + hex_line(packed["Big-endian"]),
        language=None,
    )

else:
    raw = st.text_input("Hex bytes (spaces, commas, or 0x prefixes allowed)", "12 34 56 78")
    cleaned = raw.replace("0x", "").replace("0X", "").replace(",", " ")
    cleaned = "".join(cleaned.split())
    try:
        if not cleaned or len(cleaned) % 2:
            raise ValueError("Need an even number of hex digits.")
        data = bytes.fromhex(cleaned)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    st.dataframe(byte_table(data), hide_index=True, use_container_width=True)

    rows = []
    for tname, (fmt, size) in TYPES.items():
        if len(data) < size:
            continue
        chunk = data[:size]
        row = {"Type": tname, "Bytes used": hex_line(chunk)}
        for name, p in ORDER.items():
            row[name] = struct.unpack(p + fmt, chunk)[0]
        rows.append(row)

    st.subheader(f"Interpretation of the first N bytes (input is {len(data)} bytes)")
    if rows:
        st.dataframe(pd.DataFrame(rows).astype(str), hide_index=True, use_container_width=True)
    else:
        st.warning("Provide at least 1 byte.")

with st.expander("What is endianness?"):
    st.write(
        "Endianness is the order in which a multi-byte value is stored in memory. "
        "Little-endian stores the least significant byte at the lowest address "
        "(x86, most ARM setups). Big-endian stores the most significant byte first "
        "(network byte order)."
    )
