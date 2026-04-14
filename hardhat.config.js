require("@nomicfoundation/hardhat-ethers");

module.exports = {
  solidity: "0.8.24",
  networks: {
    xlayer: {
      url: "https://rpc.xlayer.tech",
      chainId: 196,
    },
  },
};
