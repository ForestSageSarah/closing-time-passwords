// Closing Time - custom stage password codec
//
// Packs a 5x5 Lights Out grid into six characters that a person can read aloud,
// write down, and type back in without a keyboard, a link cable, or a network.
//
// Algorithm and constants are taken verbatim from the game (src/main.cpp).
// Only the return type differs: the game uses bn::string<16> from Butano, this
// header uses a plain char buffer so it builds anywhere.
//
// Layout of the 30 bits carried by six 5-bit symbols:
//
//     [ 25-bit grid payload ][ 5-bit checksum ]
//      <------ packed >> 5 --><-- packed & 31 -->
//
// Header-only, freestanding, no allocation.

#ifndef CLOSING_TIME_CODEC_HPP
#define CLOSING_TIME_CODEC_HPP

namespace closing_time
{

// 32 symbols, deliberately excluding I, O, 0 and 1 - the pairs people confuse
// when reading a code off a screen onto paper.
inline constexpr const char* CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

// XORed in so that sparse grids do not encode as runs of 'A'. A constant XOR
// does not diffuse: grids one cell apart still give codes that differ in one
// or two places.
inline constexpr unsigned CODE_MASK   = 0x13A7C5B;
inline constexpr int      CODE_LENGTH = 6;
inline constexpr unsigned GRID_BITS   = 0x1FFFFFF;  // 25 cells

struct decode_result
{
    bool     valid = false;
    unsigned grid  = 0;
};

// Five check bits mixed from the whole payload, so an error anywhere in the
// code disturbs them.
inline constexpr unsigned checksum(unsigned payload)
{
    unsigned mixed = payload ^ (payload >> 7) ^ (payload >> 13) ^ 0x1Du;
    mixed *= 0x15u;
    mixed ^= mixed >> 5;
    return mixed & 31u;
}

inline constexpr int char_index(char character)
{
    for(int index = 0; index < 32; ++index)
    {
        if(CODE_ALPHABET[index] == character)
        {
            return index;
        }
    }

    return -1;
}

// Writes CODE_LENGTH characters into out. No terminator is added.
//
// Valid input is 1..GRID_BITS (0x1FFFFFF). Bits above the 25th are silently
// dropped, and grid 0 encodes to a code that decode rejects.
inline constexpr void encode(unsigned grid, char* out)
{
    unsigned payload = (grid ^ CODE_MASK) & GRID_BITS;
    unsigned packed  = (payload << 5) | checksum(payload);

    for(int index = CODE_LENGTH - 1; index >= 0; --index)
    {
        *out++ = CODE_ALPHABET[(packed >> (index * 5)) & 31u];
    }
}

// Rejects unknown symbols, failed checksums, and the empty grid - a board with
// no lights on is already solved, so it is never a valid stage.
inline constexpr decode_result decode(const char* code)
{
    unsigned packed = 0;

    for(int index = 0; index < CODE_LENGTH; ++index)
    {
        int value = char_index(code[index]);

        if(value < 0)
        {
            return {};
        }

        packed = (packed << 5) | unsigned(value);
    }

    unsigned payload = packed >> 5;

    if(checksum(payload) != (packed & 31u))
    {
        return {};
    }

    unsigned grid = (payload ^ CODE_MASK) & GRID_BITS;

    if(grid == 0)
    {
        return {};
    }

    return { true, grid };
}

}

#endif
