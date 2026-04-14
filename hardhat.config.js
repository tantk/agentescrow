import "@nomicfoundation/hardhat-ethers";

export default {
  solidity: "0.8.24",
  networks: {
    xlayer: {
      type: "http",
      url: "https://rpc.xlayer.tech",
      chainId: 196,
    },
  },
};
