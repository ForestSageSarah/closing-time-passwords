// Closing Time - codec tests
//
// The static_asserts run at compile time, which is what proves encode and
// decode are usable in constexpr contexts. The runtime checks cover a larger
// round trip than the compiler should be asked to evaluate.

#include "closing_time_codec.hpp"

#include <cstdio>
#include <cstring>

namespace
{

struct code_buffer
{
    char text[closing_time::CODE_LENGTH + 1] = {};
};

constexpr code_buffer encoded(unsigned grid)
{
    code_buffer buffer;
    closing_time::encode(grid, buffer.text);
    return buffer;
}

constexpr bool same(const char* left, const char* right)
{
    for(int index = 0; index < closing_time::CODE_LENGTH; ++index)
    {
        if(left[index] != right[index])
        {
            return false;
        }
    }

    return true;
}

constexpr bool encodes_to(unsigned grid, const char* code)
{
    return same(encoded(grid).text, code);
}

constexpr bool decodes_to(const char* code, unsigned grid)
{
    closing_time::decode_result result = closing_time::decode(code);
    return result.valid && result.grid == grid;
}

constexpr bool rejected(const char* code)
{
    return ! closing_time::decode(code).valid;
}

// Codes the game has already shipped. These must never change.
static_assert(encodes_to(0x000ABCDE, "VBSEFD"));
static_assert(encodes_to(0x0000001,  "VW9C4U"));
static_assert(encodes_to(0x1FFFFFF,  "NMA7EX"));
static_assert(encodes_to(0x1555555,  "G8LJQ6"));
static_assert(encodes_to(0x0AAAAAA,  "3BXZTK"));
static_assert(encodes_to(0x13A7C5B,  "AAAAAU"));

static_assert(decodes_to("VBSEFD", 0x000ABCDE));
static_assert(decodes_to("VW9C4U", 0x0000001));
static_assert(decodes_to("NMA7EX", 0x1FFFFFF));
static_assert(decodes_to("AAAAAU", 0x13A7C5B));

static_assert(rejected("VW9C58"));  // the empty grid: encode(0), already solved
static_assert(rejected("vbsefd"));  // lowercase
static_assert(rejected("VBSEFI"));  // excluded lookalikes
static_assert(rejected("VBSEFO"));
static_assert(rejected("VBSEF0"));
static_assert(rejected("VBSEF1"));
static_assert(rejected("VBSEFE"));  // bad checksum
static_assert(rejected("VBSEF"));   // too short: stops at the terminator

}

int main()
{
    int failures = 0;

    // Alphabet: 32 unique symbols, none of I O 0 1.
    if(std::strlen(closing_time::CODE_ALPHABET) != 32)
    {
        std::printf("FAIL  alphabet length\n");
        ++failures;
    }

    for(int index = 0; index < 32; ++index)
    {
        char symbol = closing_time::CODE_ALPHABET[index];

        if(closing_time::char_index(symbol) != index || std::strchr("IO01", symbol))
        {
            std::printf("FAIL  alphabet symbol %c\n", symbol);
            ++failures;
        }
    }

    // Round trip over a deterministic spread of grids. 0x9E3779B1 is odd, so
    // stepping by it modulo 2^25 eventually visits every grid.
    unsigned grid = 1;

    for(int count = 0; count < 1000000; ++count)
    {
        grid = (grid + 0x9E3779B1u) & closing_time::GRID_BITS;

        if(grid == 0)
        {
            continue;
        }

        code_buffer buffer = encoded(grid);
        closing_time::decode_result result = closing_time::decode(buffer.text);

        if(! result.valid || result.grid != grid)
        {
            std::printf("FAIL  round trip 0x%07X -> %s\n", grid, buffer.text);
            ++failures;
            break;
        }
    }

    std::printf("test_codec: %s\n", failures ? "FAILED" : "ok");
    return failures ? 1 : 0;
}
